#!/usr/bin/env python3
"""C# repo scanner: methods, call graph, and Mermaid diagrams.

Purpose
- Recursively scan .cs files
- Extract namespaces/classes/methods (best-effort, regex + brace matching)
- Build an intra-repo call graph (best-effort)
- Generate simple Mermaid diagrams (flowchart + sequence diagrams)

Notes
- This is intentionally dependency-light (pure Python).
- C# syntax is complex; this aims for *useful automation*, not perfect parsing.
- Works best on typical application code (services/controllers/repositories).

Usage
  python cs_repo_scanner.py --root /path/to/repo --out-dir ./out

Outputs
- <out-dir>/cs_report.json
- <out-dir>/cs_diagrams.md
"""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


CS_EXT = ".cs"


KEYWORD_CALLS = {
    # language / control flow
    "if",
    "for",
    "foreach",
    "while",
    "switch",
    "catch",
    "using",
    "lock",
    "return",
    "throw",
    "new",
    "nameof",
    "typeof",
    "default",
    "checked",
    "unchecked",
    "sizeof",
    "await",  # await Foo() -> Foo is the call, but we filter 'await(' occurrences
}


DATA_BOTTLENECK_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "savechanges_in_loop",
        re.compile(r"\b(for|foreach|while)\b[\s\S]{0,400}?\bSaveChanges(Async)?\s*\(", re.IGNORECASE),
        "Potential hot spot: calling SaveChanges inside a loop. Batch changes and call SaveChanges once (or in controlled batches).",
    ),
    (
        "query_in_loop",
        re.compile(
            r"\b(for|foreach|while)\b[\s\S]{0,400}?(\bToList(Async)?\s*\(|\bFirst(OrDefault)?(Async)?\s*\(|\bSingle(OrDefault)?(Async)?\s*\(|\bCount(Async)?\s*\(|\bAny(Async)?\s*\()",
            re.IGNORECASE,
        ),
        "Potential N+1 / chatty access: query materialization inside a loop. Batch with joins/IN queries or prefetch into a dictionary.",
    ),
    (
        "include_fanout",
        re.compile(r"\.Include\s*\(.*?\)\s*(\.ThenInclude\s*\(.*?\)\s*){3,}", re.IGNORECASE | re.DOTALL),
        "Potential cartesian explosion: deep Include/ThenInclude chains. Prefer projection (Select DTO) or split queries.",
    ),
    (
        "sync_over_async",
        re.compile(r"\b(Result|Wait)\b", re.IGNORECASE),
        "Potential thread pool starvation: .Result/.Wait in async flows. Use await end-to-end.",
    ),
]


MODIFIERS = {
    "public",
    "private",
    "protected",
    "internal",
    "static",
    "async",
    "virtual",
    "override",
    "sealed",
    "partial",
    "extern",
    "new",
    "unsafe",
}


@dataclass(frozen=True)
class MethodId:
    namespace: str
    type_name: str
    method_name: str
    arity: int

    def display(self) -> str:
        ns = f"{self.namespace}." if self.namespace else ""
        return f"{ns}{self.type_name}.{self.method_name}/{self.arity}"

    def mermaid_node(self) -> str:
        # Mermaid ids must be simple; we keep a short hash-ish slug.
        base = f"{self.namespace}_{self.type_name}_{self.method_name}_{self.arity}".strip("_")
        return re.sub(r"[^A-Za-z0-9_]", "_", base)[:80] or "Method"


@dataclass
class MethodInfo:
    id: MethodId
    file: str
    start_line: int
    end_line: int
    modifiers: List[str]
    return_type: str
    signature: str
    calls: List[str]
    data_warnings: List[Dict[str, str]]


@dataclass
class RepoReport:
    root: str
    files_scanned: int
    methods_found: int
    classes_found: int
    namespaces_found: int
    methods: List[Dict]
    edges: List[Dict[str, str]]
    entrypoints: List[str]


def iter_cs_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        # Skip common build artifacts
        dn = set(dirnames)
        for bad in {"bin", "obj", ".git", ".vs", ".idea", "node_modules"}:
            if bad in dn:
                dirnames.remove(bad)
        for fn in filenames:
            if fn.endswith(CS_EXT) and not fn.endswith(".Designer.cs"):
                yield Path(dirpath) / fn


def strip_comments(source: str) -> str:
    """Remove // and /* */ comments, best-effort preserving strings."""

    i = 0
    n = len(source)
    out: List[str] = []

    in_line = False
    in_block = False
    in_string = False
    in_verbatim = False
    string_quote = ""

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if in_line:
            if ch == "\n":
                in_line = False
                out.append(ch)
            i += 1
            continue

        if in_block:
            if ch == "*" and nxt == "/":
                in_block = False
                i += 2
            else:
                i += 1
            continue

        if in_string:
            out.append(ch)
            if in_verbatim:
                # verbatim string: "" escapes
                if ch == '"' and nxt == '"':
                    out.append(nxt)
                    i += 2
                    continue
                if ch == '"':
                    in_string = False
                    in_verbatim = False
            else:
                if ch == "\\":
                    # escape next char
                    if i + 1 < n:
                        out.append(source[i + 1])
                        i += 2
                        continue
                if ch == string_quote:
                    in_string = False
            i += 1
            continue

        # not in comment/string
        if ch == "/" and nxt == "/":
            in_line = True
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block = True
            i += 2
            continue

        # start of string or verbatim string
        if ch == '@' and nxt == '"':
            in_string = True
            in_verbatim = True
            string_quote = '"'
            out.append(ch)
            out.append(nxt)
            i += 2
            continue
        if ch in {"\"", "'"}:
            in_string = True
            in_verbatim = False
            string_quote = ch
            out.append(ch)
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def find_namespace_stack(lines: List[str]) -> List[Tuple[int, str]]:
    """Return list of (line_index, namespace_name) occurrences."""
    ns_re = re.compile(r"^\s*namespace\s+([A-Za-z_][\w\.]*)\s*(\{|;)")
    out: List[Tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = ns_re.search(line)
        if m:
            out.append((idx, m.group(1)))
    return out


def current_namespace(namespace_marks: List[Tuple[int, str]], line_idx: int) -> str:
    """Pick last namespace declared at or above line_idx."""
    ns = ""
    for i, name in namespace_marks:
        if i <= line_idx:
            ns = name
        else:
            break
    return ns


TYPE_RE = re.compile(r"^\s*(?:\[.*?\]\s*)*(?:public|private|protected|internal)?\s*(?:sealed\s+|abstract\s+|static\s+|partial\s+)*\b(class|struct|interface|record)\s+([A-Za-z_][\w]*)")


def is_probably_method_signature(line: str) -> bool:
    if "(" not in line or ")" not in line:
        return False
    if ";" in line:
        # could be interface method; we still want those, but no body to parse
        pass
    # avoid obvious control-flow
    if re.search(r"\b(if|for|foreach|while|switch|catch|using|lock)\s*\(", line):
        return False
    # must contain an identifier before (
    if not re.search(r"[A-Za-z_][\w<>]*\s*\(", line):
        return False
    return True


METHOD_HEAD_RE = re.compile(
    r"^\s*(?:\[.*?\]\s*)*"  # attributes
    r"(?P<mods>(?:(?:public|private|protected|internal|static|async|virtual|override|sealed|partial|extern|new|unsafe)\s+)*)"
    r"(?P<rtype>[A-Za-z_][\w<>,\[\]\.?\s]*?)\s+"  # return type
    r"(?P<name>[A-Za-z_][\w]*)\s*"
    r"\((?P<params>[^\)]*)\)"
)


def count_params(param_blob: str) -> int:
    blob = param_blob.strip()
    if not blob:
        return 0
    # naive split, ignoring generics/tuples; good enough for an arity signal
    parts = [p.strip() for p in blob.split(",") if p.strip()]
    return len(parts)


def find_block_span(lines: List[str], start_line_idx: int) -> Optional[Tuple[int, int]]:
    """Given a line with a signature, find { ... } span by brace matching."""
    joined = "\n".join(lines[start_line_idx:])
    # Find first '{' after signature
    brace_pos = joined.find("{")
    if brace_pos == -1:
        return None

    # Walk from that '{' to find matching '}'
    depth = 0
    i = 0
    start_offset = brace_pos

    # Convert offset->line mapping lazily
    # Precompute line start offsets
    seg_lines = lines[start_line_idx:]
    line_starts = [0]
    for l in seg_lines[:-1]:
        line_starts.append(line_starts[-1] + len(l) + 1)

    def offset_to_line(off: int) -> int:
        # binary search could be used; linear ok for typical files
        lo = 0
        hi = len(line_starts) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if line_starts[mid] <= off < (line_starts[mid + 1] if mid + 1 < len(line_starts) else 10**18):
                return mid
            if off < line_starts[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        return 0

    while i < len(joined):
        ch = joined[i]
        if i < start_offset:
            i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end_offset = i
                start_rel_line = offset_to_line(start_offset)
                end_rel_line = offset_to_line(end_offset)
                return (start_line_idx + start_rel_line, start_line_idx + end_rel_line)
        i += 1

    return None


def extract_calls(method_body: str, local_method_names: Set[str]) -> List[str]:
    # 1) Unqualified calls: Foo(...)
    calls: Set[str] = set()
    for m in re.finditer(r"\b([A-Za-z_][\w]*)\s*\(", method_body):
        name = m.group(1)
        if name in KEYWORD_CALLS:
            continue
        if name in local_method_names:
            calls.add(name)

    # 2) Qualified calls: this.Foo(...), obj.Foo(...), Type.Foo(...)
    for m in re.finditer(r"\b([A-Za-z_][\w]*)\s*\.\s*([A-Za-z_][\w]*)\s*\(", method_body):
        qualifier, name = m.group(1), m.group(2)
        if name in KEYWORD_CALLS:
            continue
        # If it looks like 'this' or the type name, treat as local.
        if qualifier == "this" or name in local_method_names:
            if name in local_method_names:
                calls.add(name)

    return sorted(calls)


def data_warnings(method_body: str) -> List[Dict[str, str]]:
    warnings: List[Dict[str, str]] = []
    for code, pat, msg in DATA_BOTTLENECK_PATTERNS:
        if pat.search(method_body):
            warnings.append({"code": code, "message": msg})
    return warnings


def scan_file(path: Path) -> Tuple[List[str], List[MethodInfo], Set[str]]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    cleaned = strip_comments(raw)
    lines = cleaned.splitlines()

    namespace_marks = find_namespace_stack(lines)

    types: List[Tuple[int, str]] = []  # (line_idx, type_name)
    for idx, line in enumerate(lines):
        m = TYPE_RE.search(line)
        if m:
            types.append((idx, m.group(2)))

    # Best-effort: current type is last declared above the method
    def current_type(line_idx: int) -> str:
        t = "<Global>"
        for i, name in types:
            if i <= line_idx:
                t = name
            else:
                break
        return t

    # First pass: collect method heads (names) per type for call resolution
    local_methods_per_type: Dict[str, Set[str]] = {}
    for idx, line in enumerate(lines):
        if not is_probably_method_signature(line):
            continue
        mh = METHOD_HEAD_RE.search(line)
        if not mh:
            continue
        type_name = current_type(idx)
        local_methods_per_type.setdefault(type_name, set()).add(mh.group("name"))

    methods: List[MethodInfo] = []
    for idx, line in enumerate(lines):
        if not is_probably_method_signature(line):
            continue

        mh = METHOD_HEAD_RE.search(line)
        if not mh:
            continue

        ns = current_namespace(namespace_marks, idx)
        type_name = current_type(idx)
        name = mh.group("name")
        mods = [m for m in (mh.group("mods") or "").split() if m in MODIFIERS]
        rtype = " ".join(mh.group("rtype").split())
        params = mh.group("params") or ""
        arity = count_params(params)

        span = find_block_span(lines, idx)
        if span is None:
            # interface/abstract method without body
            start_line = idx + 1
            end_line = idx + 1
            body = ""
        else:
            start_idx, end_idx = span
            start_line = start_idx + 1
            end_line = end_idx + 1
            body = "\n".join(lines[start_idx : end_idx + 1])

        local_names = local_methods_per_type.get(type_name, set())
        calls = extract_calls(body, local_names) if body else []
        warnings = data_warnings(body) if body else []

        sig = line.strip()

        methods.append(
            MethodInfo(
                id=MethodId(namespace=ns, type_name=type_name, method_name=name, arity=arity),
                file=str(path),
                start_line=start_line,
                end_line=end_line,
                modifiers=mods,
                return_type=rtype,
                signature=sig,
                calls=calls,
                data_warnings=warnings,
            )
        )

    namespaces = {current_namespace(namespace_marks, i) for i in range(len(lines)) if current_namespace(namespace_marks, i)}
    return lines, methods, namespaces


def pick_entrypoints(methods: List[MethodInfo]) -> List[MethodInfo]:
    # Entry points: public methods not called by other local methods, plus Main.
    by_name: Dict[str, List[MethodInfo]] = {}
    for m in methods:
        by_name.setdefault(m.id.method_name, []).append(m)

    called: Set[str] = set()
    for m in methods:
        for c in m.calls:
            called.add(c)

    eps: List[MethodInfo] = []
    for m in methods:
        if m.id.method_name == "Main":
            eps.append(m)
            continue
        if "public" in m.modifiers and m.id.method_name not in called:
            eps.append(m)

    # Deduplicate by MethodId
    seen: Set[MethodId] = set()
    out: List[MethodInfo] = []
    for m in eps:
        if m.id not in seen:
            seen.add(m.id)
            out.append(m)
    return out


def build_edges(methods: List[MethodInfo]) -> List[Tuple[MethodId, MethodId]]:
    # Resolve calls within the same type (best-effort): a call to Foo resolves to the Foo method in same type with any arity.
    by_type_and_name: Dict[Tuple[str, str, str], List[MethodInfo]] = {}
    for m in methods:
        by_type_and_name.setdefault((m.id.namespace, m.id.type_name, m.id.method_name), []).append(m)

    edges: List[Tuple[MethodId, MethodId]] = []
    for m in methods:
        for call_name in m.calls:
            targets = by_type_and_name.get((m.id.namespace, m.id.type_name, call_name), [])
            for t in targets:
                edges.append((m.id, t.id))

    # Dedup
    uniq: Set[Tuple[MethodId, MethodId]] = set(edges)
    return sorted(uniq, key=lambda e: (e[0].display(), e[1].display()))


def mermaid_flowchart(methods: List[MethodInfo], edges: List[Tuple[MethodId, MethodId]]) -> str:
    lines: List[str] = ["```mermaid", "flowchart TD"]
    id_to_label: Dict[MethodId, str] = {}
    for m in methods:
        node = m.id.mermaid_node()
        label = m.id.display().replace("\"", "")
        id_to_label[m.id] = node
        lines.append(f"  {node}[\"{label}\"]")

    for a, b in edges:
        lines.append(f"  {id_to_label[a]} --> {id_to_label[b]}")

    lines.append("```")
    return "\n".join(lines)


def mermaid_sequence_for_entrypoint(
    entry: MethodInfo,
    methods_by_id: Dict[MethodId, MethodInfo],
    edges_by_src: Dict[MethodId, List[MethodId]],
    max_depth: int,
) -> str:
    # DFS unfold into a sequence diagram; keep it simple (single participant = type).
    # Mermaid participants should be simple identifiers.
    parts: List[str] = ["```mermaid", "sequenceDiagram"]

    caller = "Caller"
    parts.append(f"participant {caller}")

    # Participants: types encountered
    seen_types: Set[str] = set()

    def ensure_participant(type_name: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9_]", "_", type_name)[:40] or "Type"
        if safe not in seen_types:
            parts.append(f"participant {safe}")
            seen_types.add(safe)
        return safe

    def label(mid: MethodId) -> str:
        return f"{mid.method_name}()"

    root_p = ensure_participant(entry.id.type_name)
    parts.append(f"{caller}->>{root_p}: {label(entry.id)}")

    visited: Set[MethodId] = set()

    def walk(src: MethodId, depth: int) -> None:
        if depth >= max_depth:
            return
        visited.add(src)
        for dst in edges_by_src.get(src, []):
            src_p = ensure_participant(src.type_name)
            dst_p = ensure_participant(dst.type_name)
            parts.append(f"{src_p}->>{dst_p}: {label(dst)}")
            if dst not in visited:
                walk(dst, depth + 1)

    walk(entry.id, 0)
    parts.append("```")
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description="Scan .cs files, extract methods/calls, generate Mermaid diagrams.")
    ap.add_argument("--root", default=".", help="Repo root to scan")
    ap.add_argument("--out-dir", default="./out", help="Output directory")
    ap.add_argument("--max-depth", type=int, default=4, help="Max call depth for sequence diagrams")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    all_methods: List[MethodInfo] = []
    namespaces: Set[str] = set()
    classes: Set[Tuple[str, str]] = set()  # (namespace, type)

    files = list(iter_cs_files(root))
    for f in files:
        _, methods, ns = scan_file(f)
        all_methods.extend(methods)
        namespaces |= ns
        for m in methods:
            classes.add((m.id.namespace, m.id.type_name))

    edges = build_edges(all_methods)
    entrypoints = pick_entrypoints(all_methods)

    # Build helpers for sequence diagrams
    methods_by_id: Dict[MethodId, MethodInfo] = {m.id: m for m in all_methods}
    edges_by_src: Dict[MethodId, List[MethodId]] = {}
    for a, b in edges:
        edges_by_src.setdefault(a, []).append(b)

    report = RepoReport(
        root=str(root),
        files_scanned=len(files),
        methods_found=len(all_methods),
        classes_found=len(classes),
        namespaces_found=len(namespaces),
        methods=[asdict(m) for m in all_methods],
        edges=[{"from": a.display(), "to": b.display()} for a, b in edges],
        entrypoints=[m.id.display() for m in entrypoints],
    )

    (out_dir / "cs_report.json").write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")

    md_parts: List[str] = []
    md_parts.append("## C# repo scan diagrams")
    md_parts.append("")
    md_parts.append(f"Scanned **{len(files)}** .cs files, found **{len(all_methods)}** methods.")
    md_parts.append("")

    if all_methods:
        md_parts.append("### Call graph (flowchart)")
        md_parts.append("")
        md_parts.append(mermaid_flowchart(all_methods, edges))
        md_parts.append("")

        md_parts.append("### Sequence diagrams (top entrypoints)")
        md_parts.append("")
        top_eps = entrypoints[:10]
        if not top_eps:
            md_parts.append("No entrypoints detected (try scanning an app repo with public methods or a Main method).")
        for ep in top_eps:
            md_parts.append(f"#### {ep.id.display()}")
            md_parts.append("")
            md_parts.append(
                mermaid_sequence_for_entrypoint(
                    ep,
                    methods_by_id=methods_by_id,
                    edges_by_src=edges_by_src,
                    max_depth=args.max_depth,
                )
            )
            md_parts.append("")

        # Add data warnings summary
        warnings = [(m.id.display(), w) for m in all_methods for w in m.data_warnings]
        if warnings:
            md_parts.append("### Potential data-side hotspots (heuristics)")
            md_parts.append("")
            for mid, w in warnings[:50]:
                md_parts.append(f"- **{mid}**: {w['message']}")
            if len(warnings) > 50:
                md_parts.append(f"- … plus **{len(warnings) - 50}** more")
            md_parts.append("")

    else:
        md_parts.append("No `.cs` files found under the scan root.")

    (out_dir / "cs_diagrams.md").write_text("\n".join(md_parts), encoding="utf-8")

    print(f"Wrote: {out_dir / 'cs_report.json'}")
    print(f"Wrote: {out_dir / 'cs_diagrams.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
Issue Reporter Module

Generates formatted reports of code analysis results
in various output formats.
"""

import json
from datetime import datetime
from typing import Optional, TextIO
from pathlib import Path
import sys

from .models import AnalysisResult, Issue, Severity


class IssueReporter:
    """
    Issue Reporter
    
    Generates formatted reports of code analysis results.
    """
    
    # ANSI color codes
    RESET = "\033[0m"
    BOLD = "\033[1m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    MAGENTA = "\033[95m"
    
    SEVERITY_COLORS = {
        Severity.CRITICAL: RED,
        Severity.HIGH: YELLOW,
        Severity.MEDIUM: BLUE,
        Severity.LOW: CYAN,
        Severity.INFO: GREEN,
    }
    
    SEVERITY_ICONS = {
        Severity.CRITICAL: "🔴",
        Severity.HIGH: "🟠",
        Severity.MEDIUM: "🟡",
        Severity.LOW: "🔵",
        Severity.INFO: "⚪",
    }
    
    def __init__(self, use_colors: bool = True, use_icons: bool = True):
        """
        Initialize the reporter.
        
        Args:
            use_colors: Whether to use ANSI colors in output
            use_icons: Whether to use emoji icons in output
        """
        self.use_colors = use_colors
        self.use_icons = use_icons
    
    def _colorize(self, text: str, color: str) -> str:
        """Apply color to text if colors are enabled."""
        if self.use_colors:
            return f"{color}{text}{self.RESET}"
        return text
    
    def _get_severity_indicator(self, severity: Severity) -> str:
        """Get the severity indicator (icon and/or colored text)."""
        icon = self.SEVERITY_ICONS.get(severity, "") if self.use_icons else ""
        color = self.SEVERITY_COLORS.get(severity, "")
        text = self._colorize(severity.value.upper(), color)
        return f"{icon} {text}" if icon else text
    
    def format_issue(self, issue: Issue, verbose: bool = False) -> str:
        """
        Format a single issue for display.
        
        Args:
            issue: The issue to format
            verbose: Whether to include full details
            
        Returns:
            Formatted issue string
        """
        lines = []
        
        # Header with severity and title
        severity_indicator = self._get_severity_indicator(issue.severity)
        lines.append(f"{severity_indicator} [{issue.rule_id}] {self._colorize(issue.title, self.BOLD)}")
        
        # Location
        lines.append(f"   📍 {issue.location}")
        
        # Description
        lines.append(f"   📝 {issue.description}")
        
        if verbose:
            # Code snippet
            if issue.code_snippet:
                lines.append(f"   📄 Code:")
                for line in issue.code_snippet.split('\n')[:5]:
                    lines.append(f"      {line}")
            
            # Suggestion
            if issue.suggestion:
                lines.append(f"   💡 {self._colorize('Suggestion:', self.GREEN)} {issue.suggestion}")
            
            # Fix example
            if issue.fix_example:
                lines.append(f"   ✏️  {self._colorize('Fix example:', self.CYAN)}")
                for line in issue.fix_example.split('\n'):
                    lines.append(f"      {line}")
            
            # References
            if issue.references:
                lines.append(f"   🔗 References:")
                for ref in issue.references:
                    lines.append(f"      - {ref}")
        
        return '\n'.join(lines)
    
    def print_report(
        self,
        result: AnalysisResult,
        output: Optional[TextIO] = None,
        verbose: bool = True,
        group_by_file: bool = True
    ):
        """
        Print a formatted report to the console.
        
        Args:
            result: The analysis result to report
            output: Output stream (defaults to stdout)
            verbose: Whether to include full issue details
            group_by_file: Whether to group issues by file
        """
        output = output or sys.stdout
        
        # Header
        print(self._colorize("\n" + "=" * 70, self.BOLD), file=output)
        print(self._colorize("🔍 AGENTIC AI CODE ISSUE FINDER - ANALYSIS REPORT", self.BOLD), file=output)
        print(self._colorize("=" * 70, self.BOLD), file=output)
        
        # Summary
        print(f"\n📊 {self._colorize('SUMMARY', self.BOLD)}", file=output)
        print(f"   Repository: {result.repo_path}", file=output)
        print(f"   Files analyzed: {result.files_analyzed}", file=output)
        print(f"   Analysis time: {result.analysis_time:.2f}s", file=output)
        print(f"   Total issues: {len(result.issues)}", file=output)
        
        # Issues by severity
        print(f"\n   {self._colorize('Issues by Severity:', self.BOLD)}", file=output)
        for severity in Severity:
            count = result.issue_count_by_severity[severity.value]
            if count > 0:
                indicator = self._get_severity_indicator(severity)
                print(f"      {indicator}: {count}", file=output)
        
        # Issues by category
        print(f"\n   {self._colorize('Issues by Category:', self.BOLD)}", file=output)
        for category, count in result.issue_count_by_category.items():
            if count > 0:
                print(f"      📁 {category}: {count}", file=output)
        
        if not result.issues:
            print(f"\n✅ {self._colorize('No issues found! Your code looks great!', self.GREEN)}", file=output)
            return
        
        # Detailed issues
        print(f"\n{'=' * 70}", file=output)
        print(f"📋 {self._colorize('DETAILED ISSUES', self.BOLD)}", file=output)
        print(f"{'=' * 70}\n", file=output)
        
        if group_by_file:
            issues_by_file = result.get_issues_by_file()
            for file_path, issues in issues_by_file.items():
                rel_path = Path(file_path).name
                print(f"\n📁 {self._colorize(rel_path, self.MAGENTA)} ({len(issues)} issues)", file=output)
                print(f"   {file_path}", file=output)
                print("-" * 60, file=output)
                
                for issue in issues:
                    print(self.format_issue(issue, verbose=verbose), file=output)
                    print(file=output)
        else:
            for issue in result.issues:
                print(self.format_issue(issue, verbose=verbose), file=output)
                print(file=output)
        
        # Footer
        print("=" * 70, file=output)
        print(f"📅 Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", file=output)
        print("=" * 70, file=output)
    
    def to_json(self, result: AnalysisResult, pretty: bool = True) -> str:
        """
        Convert analysis result to JSON.
        
        Args:
            result: The analysis result
            pretty: Whether to format with indentation
            
        Returns:
            JSON string
        """
        data = {
            "metadata": {
                "repo_path": result.repo_path,
                "files_analyzed": result.files_analyzed,
                "analysis_time_seconds": round(result.analysis_time, 2),
                "timestamp": result.timestamp.isoformat(),
                "total_issues": len(result.issues)
            },
            "summary": {
                "by_severity": result.issue_count_by_severity,
                "by_category": result.issue_count_by_category,
                "has_critical_issues": result.has_critical_issues
            },
            "issues": [issue.to_dict() for issue in result.issues]
        }
        
        if pretty:
            return json.dumps(data, indent=2)
        return json.dumps(data)
    
    def to_markdown(self, result: AnalysisResult) -> str:
        """
        Convert analysis result to Markdown format.
        
        Args:
            result: The analysis result
            
        Returns:
            Markdown string
        """
        lines = [
            "# Code Analysis Report",
            "",
            "## Summary",
            "",
            f"- **Repository:** `{result.repo_path}`",
            f"- **Files analyzed:** {result.files_analyzed}",
            f"- **Analysis time:** {result.analysis_time:.2f}s",
            f"- **Total issues:** {len(result.issues)}",
            "",
            "### Issues by Severity",
            "",
            "| Severity | Count |",
            "|----------|-------|",
        ]
        
        for severity in Severity:
            count = result.issue_count_by_severity[severity.value]
            lines.append(f"| {severity.value.capitalize()} | {count} |")
        
        lines.extend([
            "",
            "### Issues by Category",
            "",
            "| Category | Count |",
            "|----------|-------|",
        ])
        
        for category, count in result.issue_count_by_category.items():
            if count > 0:
                lines.append(f"| {category.replace('_', ' ').title()} | {count} |")
        
        if result.issues:
            lines.extend([
                "",
                "---",
                "",
                "## Detailed Issues",
                ""
            ])
            
            issues_by_file = result.get_issues_by_file()
            for file_path, issues in issues_by_file.items():
                lines.append(f"### 📁 `{Path(file_path).name}`")
                lines.append(f"*{file_path}*")
                lines.append("")
                
                for issue in issues:
                    severity_emoji = self.SEVERITY_ICONS.get(issue.severity, "⚪")
                    lines.append(f"#### {severity_emoji} [{issue.rule_id}] {issue.title}")
                    lines.append(f"**Line {issue.location.start_line}** | Severity: `{issue.severity.value}` | Category: `{issue.category.value}`")
                    lines.append("")
                    lines.append(f"> {issue.description}")
                    lines.append("")
                    
                    if issue.code_snippet:
                        lines.append("**Code:**")
                        lines.append("```python")
                        lines.append(issue.code_snippet[:500])
                        lines.append("```")
                        lines.append("")
                    
                    if issue.suggestion:
                        lines.append(f"💡 **Suggestion:** {issue.suggestion}")
                        lines.append("")
                    
                    if issue.fix_example:
                        lines.append("**Fix example:**")
                        lines.append("```python")
                        lines.append(issue.fix_example)
                        lines.append("```")
                        lines.append("")
                    
                    lines.append("---")
                    lines.append("")
        
        lines.extend([
            "",
            f"*Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"
        ])
        
        return '\n'.join(lines)
    
    def save_report(
        self,
        result: AnalysisResult,
        output_path: str,
        format: str = "markdown"
    ):
        """
        Save the report to a file.
        
        Args:
            result: The analysis result
            output_path: Path to save the report
            format: Output format ('markdown', 'json', 'text')
        """
        if format == "json":
            content = self.to_json(result)
        elif format == "markdown":
            content = self.to_markdown(result)
        else:
            # Text format - capture print output
            import io
            buffer = io.StringIO()
            self.use_colors = False
            self.print_report(result, output=buffer, verbose=True)
            content = buffer.getvalue()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

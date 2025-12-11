#!/usr/bin/env python3
"""
Agentic AI Code Issue Finder - Main Runner

This script runs the code analyzer on a repository and reports all issues found.

Usage:
    python run_code_analyzer.py [path] [options]

Examples:
    python run_code_analyzer.py                    # Analyze current directory
    python run_code_analyzer.py /path/to/repo      # Analyze specific path
    python run_code_analyzer.py . --format json    # Output as JSON
    python run_code_analyzer.py . --min-severity medium  # Only medium+ severity
"""

import argparse
import sys
from pathlib import Path

# Add the current directory to the path for imports
sys.path.insert(0, str(Path(__file__).parent))

from code_issue_finder import RepositoryScanner, IssueReporter
from code_issue_finder.models import Severity, IssueCategory


def main():
    parser = argparse.ArgumentParser(
        description="🔍 Agentic AI Code Issue Finder - Analyze code for bugs, security issues, and best practices",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_code_analyzer.py .                     # Analyze current directory
  python run_code_analyzer.py /path/to/repo         # Analyze specific repo
  python run_code_analyzer.py . --format json       # Output as JSON
  python run_code_analyzer.py . --min-severity high # Only high+ severity issues
  python run_code_analyzer.py . --save-report report.md  # Save to file
        """
    )
    
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to the repository or file to analyze (default: current directory)"
    )
    
    parser.add_argument(
        "--format", "-f",
        choices=["text", "json", "markdown"],
        default="text",
        help="Output format (default: text)"
    )
    
    parser.add_argument(
        "--min-severity", "-s",
        choices=["critical", "high", "medium", "low", "info"],
        default="info",
        help="Minimum severity level to report (default: info)"
    )
    
    parser.add_argument(
        "--exclude-category", "-e",
        action="append",
        choices=["security", "bug", "performance", "best_practice", "error_handling", 
                 "code_quality", "maintainability", "type_safety"],
        help="Categories to exclude (can be specified multiple times)"
    )
    
    parser.add_argument(
        "--save-report", "-o",
        help="Save report to file (format determined by extension or --format)"
    )
    
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )
    
    parser.add_argument(
        "--no-icons",
        action="store_true",
        help="Disable emoji icons in output"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=True,
        help="Show detailed issue information (default: True)"
    )
    
    parser.add_argument(
        "--brief", "-b",
        action="store_true",
        help="Show brief issue information only"
    )
    
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Only show statistics, no detailed issues"
    )
    
    args = parser.parse_args()
    
    # Resolve path
    target_path = Path(args.path).resolve()
    
    if not target_path.exists():
        print(f"❌ Error: Path does not exist: {target_path}", file=sys.stderr)
        sys.exit(1)
    
    # Map severity string to enum
    severity_map = {
        "critical": Severity.CRITICAL,
        "high": Severity.HIGH,
        "medium": Severity.MEDIUM,
        "low": Severity.LOW,
        "info": Severity.INFO,
    }
    min_severity = severity_map[args.min_severity]
    
    # Map category strings to enums
    exclude_categories = None
    if args.exclude_category:
        category_map = {
            "security": IssueCategory.SECURITY,
            "bug": IssueCategory.BUG,
            "performance": IssueCategory.PERFORMANCE,
            "best_practice": IssueCategory.BEST_PRACTICE,
            "error_handling": IssueCategory.ERROR_HANDLING,
            "code_quality": IssueCategory.CODE_QUALITY,
            "maintainability": IssueCategory.MAINTAINABILITY,
            "type_safety": IssueCategory.TYPE_SAFETY,
        }
        exclude_categories = [category_map[c] for c in args.exclude_category]
    
    # Create scanner and run analysis
    print(f"🔍 Analyzing: {target_path}", file=sys.stderr)
    print(f"   Minimum severity: {args.min_severity}", file=sys.stderr)
    if exclude_categories:
        print(f"   Excluding categories: {args.exclude_category}", file=sys.stderr)
    print("", file=sys.stderr)
    
    scanner = RepositoryScanner()
    result = scanner.scan(
        str(target_path),
        min_severity=min_severity,
        exclude_categories=exclude_categories
    )
    
    # Create reporter
    reporter = IssueReporter(
        use_colors=not args.no_color and args.format == "text",
        use_icons=not args.no_icons
    )
    
    # Generate output
    if args.format == "json":
        print(reporter.to_json(result))
    elif args.format == "markdown":
        print(reporter.to_markdown(result))
    else:
        verbose = args.verbose and not args.brief
        reporter.print_report(result, verbose=verbose)
    
    # Save report if requested
    if args.save_report:
        save_path = Path(args.save_report)
        # Determine format from extension if not specified
        ext = save_path.suffix.lower()
        save_format = args.format
        if ext == ".json":
            save_format = "json"
        elif ext == ".md":
            save_format = "markdown"
        
        reporter.save_report(result, str(save_path), format=save_format)
        print(f"\n📄 Report saved to: {save_path}", file=sys.stderr)
    
    # Exit with error code if critical issues found
    if result.has_critical_issues:
        sys.exit(2)
    elif len(result.issues) > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()

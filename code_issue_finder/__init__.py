"""
Agentic AI Code Issue Finder Framework

An intelligent framework for scanning code repositories and identifying
bugs, security vulnerabilities, performance issues, and best practice violations.
"""

__version__ = "1.0.0"
__author__ = "AI Code Analyzer"

from .analyzer import CodeAnalyzer
from .scanner import RepositoryScanner
from .reporter import IssueReporter
from .models import Issue, Severity, IssueCategory

__all__ = [
    "CodeAnalyzer",
    "RepositoryScanner", 
    "IssueReporter",
    "Issue",
    "Severity",
    "IssueCategory"
]

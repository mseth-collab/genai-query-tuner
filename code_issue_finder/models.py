"""
Data models for the Code Issue Finder Framework
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime


class Severity(Enum):
    """Issue severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"
    
    @property
    def color(self) -> str:
        """ANSI color code for terminal output"""
        colors = {
            "critical": "\033[91m",  # Red
            "high": "\033[93m",      # Yellow
            "medium": "\033[94m",    # Blue
            "low": "\033[96m",       # Cyan
            "info": "\033[92m"       # Green
        }
        return colors.get(self.value, "\033[0m")
    
    @property
    def priority(self) -> int:
        """Numeric priority for sorting (lower = more critical)"""
        priorities = {
            "critical": 1,
            "high": 2,
            "medium": 3,
            "low": 4,
            "info": 5
        }
        return priorities.get(self.value, 5)


class IssueCategory(Enum):
    """Categories of code issues"""
    SECURITY = "security"
    BUG = "bug"
    PERFORMANCE = "performance"
    BEST_PRACTICE = "best_practice"
    ERROR_HANDLING = "error_handling"
    CODE_QUALITY = "code_quality"
    MAINTAINABILITY = "maintainability"
    TYPE_SAFETY = "type_safety"


@dataclass
class CodeLocation:
    """Represents a location in the source code"""
    file_path: str
    start_line: int
    end_line: Optional[int] = None
    column: Optional[int] = None
    
    def __str__(self) -> str:
        loc = f"{self.file_path}:{self.start_line}"
        if self.end_line and self.end_line != self.start_line:
            loc += f"-{self.end_line}"
        return loc


@dataclass
class Issue:
    """Represents a code issue found by the analyzer"""
    rule_id: str
    title: str
    description: str
    severity: Severity
    category: IssueCategory
    location: CodeLocation
    code_snippet: str
    suggestion: str
    fix_example: Optional[str] = None
    references: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __str__(self) -> str:
        return f"[{self.severity.value.upper()}] {self.title} at {self.location}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert issue to dictionary for JSON serialization"""
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity.value,
            "category": self.category.value,
            "location": {
                "file": self.location.file_path,
                "start_line": self.location.start_line,
                "end_line": self.location.end_line
            },
            "code_snippet": self.code_snippet,
            "suggestion": self.suggestion,
            "fix_example": self.fix_example,
            "references": self.references
        }


@dataclass
class AnalysisResult:
    """Result of analyzing a repository"""
    repo_path: str
    files_analyzed: int
    issues: List[Issue]
    analysis_time: float
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def issue_count_by_severity(self) -> Dict[str, int]:
        """Count issues by severity level"""
        counts = {s.value: 0 for s in Severity}
        for issue in self.issues:
            counts[issue.severity.value] += 1
        return counts
    
    @property
    def issue_count_by_category(self) -> Dict[str, int]:
        """Count issues by category"""
        counts = {c.value: 0 for c in IssueCategory}
        for issue in self.issues:
            counts[issue.category.value] += 1
        return counts
    
    @property
    def has_critical_issues(self) -> bool:
        """Check if there are any critical issues"""
        return any(i.severity == Severity.CRITICAL for i in self.issues)
    
    def get_issues_by_file(self) -> Dict[str, List[Issue]]:
        """Group issues by file path"""
        by_file: Dict[str, List[Issue]] = {}
        for issue in self.issues:
            path = issue.location.file_path
            if path not in by_file:
                by_file[path] = []
            by_file[path].append(issue)
        return by_file

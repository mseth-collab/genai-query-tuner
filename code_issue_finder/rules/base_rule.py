"""
Base rule class for code analysis rules
"""

import ast
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Dict, Any, Tuple
from ..models import Issue, Severity, IssueCategory, CodeLocation


@dataclass
class RuleResult:
    """Result from applying a rule"""
    issues: List[Issue]
    passed: bool = True


class BaseRule(ABC):
    """Base class for all code analysis rules"""
    
    RULE_ID: str = "BASE-001"
    RULE_NAME: str = "Base Rule"
    DESCRIPTION: str = "Base rule description"
    SEVERITY: Severity = Severity.INFO
    CATEGORY: IssueCategory = IssueCategory.CODE_QUALITY
    
    def __init__(self, file_path: str, source_code: str, ast_tree: Optional[ast.AST] = None):
        self.file_path = file_path
        self.source_code = source_code
        self.lines = source_code.split('\n')
        self.ast_tree = ast_tree
        self.issues: List[Issue] = []
    
    @abstractmethod
    def check(self) -> RuleResult:
        """Run the rule check and return results"""
        pass
    
    def get_line(self, line_number: int) -> str:
        """Get a specific line of code (1-indexed)"""
        if 1 <= line_number <= len(self.lines):
            return self.lines[line_number - 1]
        return ""
    
    def get_lines(self, start: int, end: int) -> str:
        """Get a range of lines (1-indexed, inclusive)"""
        if start < 1:
            start = 1
        if end > len(self.lines):
            end = len(self.lines)
        return '\n'.join(self.lines[start-1:end])
    
    def create_issue(
        self,
        title: str,
        description: str,
        start_line: int,
        suggestion: str,
        end_line: Optional[int] = None,
        fix_example: Optional[str] = None,
        severity: Optional[Severity] = None,
        category: Optional[IssueCategory] = None,
        references: Optional[List[str]] = None
    ) -> Issue:
        """Helper to create an issue"""
        # Get code snippet
        if end_line:
            code_snippet = self.get_lines(start_line, end_line)
        else:
            code_snippet = self.get_line(start_line)
        
        return Issue(
            rule_id=self.RULE_ID,
            title=title,
            description=description,
            severity=severity or self.SEVERITY,
            category=category or self.CATEGORY,
            location=CodeLocation(
                file_path=self.file_path,
                start_line=start_line,
                end_line=end_line
            ),
            code_snippet=code_snippet,
            suggestion=suggestion,
            fix_example=fix_example,
            references=references or []
        )
    
    def find_pattern(self, pattern: str, flags: int = 0) -> List[Tuple[int, str, re.Match]]:
        """Find all matches of a regex pattern in the source code"""
        matches = []
        regex = re.compile(pattern, flags)
        for i, line in enumerate(self.lines, 1):
            for match in regex.finditer(line):
                matches.append((i, line, match))
        return matches
    
    def walk_ast(self) -> List[ast.AST]:
        """Walk the AST and return all nodes"""
        if self.ast_tree is None:
            return []
        return list(ast.walk(self.ast_tree))
    
    def find_ast_nodes(self, node_type: type) -> List[ast.AST]:
        """Find all AST nodes of a specific type"""
        if self.ast_tree is None:
            return []
        return [node for node in ast.walk(self.ast_tree) if isinstance(node, node_type)]

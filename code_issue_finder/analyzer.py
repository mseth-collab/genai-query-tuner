"""
Core Code Analyzer Module

This module provides the main analysis engine that coordinates
all the rule checks and produces comprehensive analysis results.
"""

import ast
import time
from pathlib import Path
from typing import List, Dict, Optional, Type
from concurrent.futures import ThreadPoolExecutor, as_completed

from .models import Issue, AnalysisResult, Severity, IssueCategory
from .rules.base_rule import BaseRule, RuleResult
from .rules.security_rules import SecurityRules
from .rules.bug_rules import BugRules
from .rules.performance_rules import PerformanceRules
from .rules.best_practices_rules import BestPracticesRules


class CodeAnalyzer:
    """
    Agentic AI Code Analyzer
    
    Analyzes Python source code files to detect issues across
    multiple categories including security, bugs, performance,
    and best practices.
    """
    
    # All available rule classes
    DEFAULT_RULES: List[Type[BaseRule]] = [
        SecurityRules,
        BugRules,
        PerformanceRules,
        BestPracticesRules,
    ]
    
    def __init__(
        self,
        rules: Optional[List[Type[BaseRule]]] = None,
        min_severity: Severity = Severity.INFO,
        exclude_categories: Optional[List[IssueCategory]] = None,
        exclude_rules: Optional[List[str]] = None
    ):
        """
        Initialize the analyzer.
        
        Args:
            rules: List of rule classes to use (defaults to all rules)
            min_severity: Minimum severity level to report
            exclude_categories: Categories to exclude from analysis
            exclude_rules: Rule IDs to exclude from analysis
        """
        self.rules = rules or self.DEFAULT_RULES
        self.min_severity = min_severity
        self.exclude_categories = exclude_categories or []
        self.exclude_rules = exclude_rules or []
        
    def analyze_file(self, file_path: str) -> List[Issue]:
        """
        Analyze a single Python file.
        
        Args:
            file_path: Path to the Python file
            
        Returns:
            List of issues found in the file
        """
        issues: List[Issue] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
        except Exception as e:
            return [Issue(
                rule_id="ANALYZER-001",
                title="File Read Error",
                description=f"Could not read file: {str(e)}",
                severity=Severity.HIGH,
                category=IssueCategory.BUG,
                location=type('obj', (object,), {
                    'file_path': file_path,
                    'start_line': 0,
                    'end_line': None
                })(),
                code_snippet="",
                suggestion="Check file permissions and encoding"
            )]
        
        # Parse AST
        ast_tree = None
        try:
            ast_tree = ast.parse(source_code)
        except SyntaxError as e:
            issues.append(Issue(
                rule_id="ANALYZER-002",
                title="Syntax Error",
                description=f"Python syntax error: {str(e)}",
                severity=Severity.CRITICAL,
                category=IssueCategory.BUG,
                location=type('obj', (object,), {
                    'file_path': file_path,
                    'start_line': e.lineno or 0,
                    'end_line': None
                })(),
                code_snippet=e.text or "",
                suggestion="Fix the syntax error"
            ))
            # Continue with pattern-based checks even if AST parsing fails
        
        # Run all rules
        for rule_class in self.rules:
            try:
                rule = rule_class(file_path, source_code, ast_tree)
                result = rule.check()
                
                for issue in result.issues:
                    # Filter by severity
                    if issue.severity.priority > self.min_severity.priority:
                        continue
                    
                    # Filter by category
                    if issue.category in self.exclude_categories:
                        continue
                    
                    # Filter by rule ID
                    if issue.rule_id in self.exclude_rules:
                        continue
                    
                    issues.append(issue)
                    
            except Exception as e:
                # Don't fail the entire analysis if one rule fails
                pass
        
        return issues
    
    def analyze_files(
        self,
        file_paths: List[str],
        parallel: bool = True,
        max_workers: int = 4
    ) -> AnalysisResult:
        """
        Analyze multiple Python files.
        
        Args:
            file_paths: List of file paths to analyze
            parallel: Whether to analyze files in parallel
            max_workers: Maximum number of worker threads
            
        Returns:
            AnalysisResult containing all issues found
        """
        start_time = time.time()
        all_issues: List[Issue] = []
        
        if parallel and len(file_paths) > 1:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_file = {
                    executor.submit(self.analyze_file, fp): fp 
                    for fp in file_paths
                }
                for future in as_completed(future_to_file):
                    try:
                        issues = future.result()
                        all_issues.extend(issues)
                    except Exception as e:
                        pass
        else:
            for file_path in file_paths:
                issues = self.analyze_file(file_path)
                all_issues.extend(issues)
        
        # Sort issues by severity and then by file
        all_issues.sort(key=lambda i: (i.severity.priority, i.location.file_path, i.location.start_line))
        
        analysis_time = time.time() - start_time
        
        return AnalysisResult(
            repo_path=str(Path(file_paths[0]).parent) if file_paths else "",
            files_analyzed=len(file_paths),
            issues=all_issues,
            analysis_time=analysis_time
        )
    
    def get_summary(self, result: AnalysisResult) -> Dict:
        """
        Get a summary of the analysis result.
        
        Args:
            result: The analysis result to summarize
            
        Returns:
            Dictionary with summary statistics
        """
        return {
            "files_analyzed": result.files_analyzed,
            "total_issues": len(result.issues),
            "by_severity": result.issue_count_by_severity,
            "by_category": result.issue_count_by_category,
            "has_critical": result.has_critical_issues,
            "analysis_time_seconds": round(result.analysis_time, 2)
        }

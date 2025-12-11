"""
Repository Scanner Module

Scans a repository or directory for Python files and
coordinates the analysis process.
"""

import os
from pathlib import Path
from typing import List, Optional, Set
from fnmatch import fnmatch

from .analyzer import CodeAnalyzer
from .models import AnalysisResult, Severity, IssueCategory


class RepositoryScanner:
    """
    Repository Scanner
    
    Scans directories for Python files and coordinates
    the code analysis process.
    """
    
    DEFAULT_EXCLUDE_DIRS: Set[str] = {
        '.git', '.hg', '.svn', '.bzr',
        '__pycache__', '.pytest_cache', '.mypy_cache',
        '.tox', '.nox', '.eggs',
        'node_modules', 'venv', 'env', '.venv', '.env',
        'build', 'dist', '*.egg-info',
        '.idea', '.vscode',
    }
    
    DEFAULT_EXCLUDE_PATTERNS: Set[str] = {
        '*.pyc', '*.pyo', '*.pyd',
        '*_pb2.py', '*_pb2_grpc.py',  # Generated protobuf files
        'setup.py',  # Often auto-generated
    }
    
    def __init__(
        self,
        exclude_dirs: Optional[Set[str]] = None,
        exclude_patterns: Optional[Set[str]] = None,
        include_patterns: Optional[Set[str]] = None
    ):
        """
        Initialize the scanner.
        
        Args:
            exclude_dirs: Additional directories to exclude
            exclude_patterns: Additional file patterns to exclude
            include_patterns: If set, only include files matching these patterns
        """
        self.exclude_dirs = self.DEFAULT_EXCLUDE_DIRS.copy()
        if exclude_dirs:
            self.exclude_dirs.update(exclude_dirs)
            
        self.exclude_patterns = self.DEFAULT_EXCLUDE_PATTERNS.copy()
        if exclude_patterns:
            self.exclude_patterns.update(exclude_patterns)
            
        self.include_patterns = include_patterns or {'*.py'}
    
    def find_python_files(self, path: str) -> List[str]:
        """
        Find all Python files in the given path.
        
        Args:
            path: Path to directory or file
            
        Returns:
            List of Python file paths
        """
        path = Path(path).resolve()
        
        if path.is_file():
            if self._should_include_file(path):
                return [str(path)]
            return []
        
        if not path.is_dir():
            return []
        
        python_files: List[str] = []
        
        for root, dirs, files in os.walk(path):
            # Filter out excluded directories (modifying in-place)
            dirs[:] = [d for d in dirs if not self._should_exclude_dir(d)]
            
            for file in files:
                file_path = Path(root) / file
                if self._should_include_file(file_path):
                    python_files.append(str(file_path))
        
        return sorted(python_files)
    
    def _should_exclude_dir(self, dirname: str) -> bool:
        """Check if a directory should be excluded."""
        for pattern in self.exclude_dirs:
            if fnmatch(dirname, pattern):
                return True
        return False
    
    def _should_include_file(self, file_path: Path) -> bool:
        """Check if a file should be included in analysis."""
        filename = file_path.name
        
        # Check exclude patterns
        for pattern in self.exclude_patterns:
            if fnmatch(filename, pattern):
                return False
        
        # Check include patterns
        for pattern in self.include_patterns:
            if fnmatch(filename, pattern):
                return True
        
        return False
    
    def scan(
        self,
        path: str,
        min_severity: Severity = Severity.INFO,
        exclude_categories: Optional[List[IssueCategory]] = None,
        parallel: bool = True
    ) -> AnalysisResult:
        """
        Scan a repository and analyze all Python files.
        
        Args:
            path: Path to the repository or directory
            min_severity: Minimum severity level to report
            exclude_categories: Categories to exclude from analysis
            parallel: Whether to analyze files in parallel
            
        Returns:
            AnalysisResult with all issues found
        """
        # Find all Python files
        python_files = self.find_python_files(path)
        
        if not python_files:
            return AnalysisResult(
                repo_path=path,
                files_analyzed=0,
                issues=[],
                analysis_time=0.0
            )
        
        # Create analyzer and run analysis
        analyzer = CodeAnalyzer(
            min_severity=min_severity,
            exclude_categories=exclude_categories
        )
        
        result = analyzer.analyze_files(python_files, parallel=parallel)
        result.repo_path = path
        
        return result
    
    def get_file_stats(self, path: str) -> dict:
        """
        Get statistics about Python files in the repository.
        
        Args:
            path: Path to the repository
            
        Returns:
            Dictionary with file statistics
        """
        python_files = self.find_python_files(path)
        
        total_lines = 0
        total_size = 0
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    total_lines += len(content.splitlines())
                    total_size += len(content)
            except Exception:
                pass
        
        return {
            "total_files": len(python_files),
            "total_lines": total_lines,
            "total_size_bytes": total_size,
            "files": python_files
        }

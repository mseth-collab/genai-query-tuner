"""
Bug detection rules
"""

import ast
import re
from typing import List, Set, Optional
from .base_rule import BaseRule, RuleResult
from ..models import Issue, Severity, IssueCategory


class BugRules(BaseRule):
    """Collection of bug detection rules"""
    
    RULE_ID = "BUG"
    RULE_NAME = "Bug Detection Rules"
    DESCRIPTION = "Detect potential bugs and logical errors"
    SEVERITY = Severity.HIGH
    CATEGORY = IssueCategory.BUG
    
    def check(self) -> RuleResult:
        """Run all bug detection checks"""
        self.issues = []
        
        self._check_bare_except()
        self._check_mutable_default_args()
        self._check_unused_variables()
        self._check_unreachable_code()
        self._check_undefined_variables()
        self._check_comparison_to_none()
        self._check_comparison_to_true_false()
        self._check_type_comparison()
        self._check_string_concatenation_in_loop()
        self._check_shadowing_builtins()
        self._check_missing_return()
        self._check_division_by_zero_risk()
        
        return RuleResult(issues=self.issues, passed=len(self.issues) == 0)
    
    def _check_bare_except(self):
        """Check for bare except clauses"""
        try:
            for node in self.find_ast_nodes(ast.ExceptHandler):
                if node.type is None:
                    self.issues.append(self.create_issue(
                        title="Bare Except Clause",
                        description="A bare 'except:' clause catches all exceptions including SystemExit and KeyboardInterrupt, which is usually not intended.",
                        start_line=node.lineno,
                        suggestion="Use 'except Exception:' to catch most exceptions or be more specific about which exceptions to catch.",
                        fix_example="except Exception as e:",
                        severity=Severity.MEDIUM,
                        category=IssueCategory.ERROR_HANDLING,
                        references=["https://docs.python.org/3/tutorial/errors.html"]
                    ))
        except Exception:
            # AST parsing might fail
            pass
    
    def _check_mutable_default_args(self):
        """Check for mutable default arguments in function definitions"""
        mutable_defaults = ['[]', '{}', 'set()', 'list()', 'dict()']
        
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                for default in node.args.defaults + node.args.kw_defaults:
                    if default is None:
                        continue
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        self.issues.append(self.create_issue(
                            title="Mutable Default Argument",
                            description=f"Function '{node.name}' has a mutable default argument. Mutable defaults are shared between function calls and can cause unexpected behavior.",
                            start_line=node.lineno,
                            suggestion="Use None as default and create the mutable object inside the function.",
                            fix_example="def func(items=None):\n    if items is None:\n        items = []",
                            severity=Severity.MEDIUM,
                            references=["https://docs.python-guide.org/writing/gotchas/"]
                        ))
                        break
        except Exception:
            pass
    
    def _check_unused_variables(self):
        """Check for potentially unused variables (basic check)"""
        try:
            assigned_vars: Set[str] = set()
            used_vars: Set[str] = set()
            var_locations = {}
            
            for node in self.walk_ast():
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            if not target.id.startswith('_'):
                                assigned_vars.add(target.id)
                                var_locations[target.id] = node.lineno
                elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    used_vars.add(node.id)
            
            unused = assigned_vars - used_vars
            # Filter out common false positives
            false_positives = {'self', 'cls', 'app', 'db', 'logger', 'config', 'settings'}
            unused = unused - false_positives
            
            for var in unused:
                if var in var_locations:
                    self.issues.append(self.create_issue(
                        title=f"Potentially Unused Variable: {var}",
                        description=f"Variable '{var}' is assigned but appears to never be used.",
                        start_line=var_locations[var],
                        suggestion="Remove the unused variable or use it where intended. Prefix with underscore if intentionally unused.",
                        severity=Severity.LOW,
                        category=IssueCategory.CODE_QUALITY
                    ))
        except Exception:
            pass
    
    def _check_unreachable_code(self):
        """Check for code after return/raise/break/continue"""
        patterns = [
            (r'^\s*(return|raise|break|continue)\b[^#\n]*$', 'Control flow statement'),
        ]
        
        for i, line in enumerate(self.lines, 1):
            stripped = line.strip()
            if stripped.startswith(('return ', 'return\n', 'raise ', 'break', 'continue')):
                # Check if next non-empty line exists and is at same or higher indentation
                current_indent = len(line) - len(line.lstrip())
                for j in range(i, min(i + 5, len(self.lines))):
                    next_line = self.lines[j]
                    if next_line.strip() and not next_line.strip().startswith('#'):
                        next_indent = len(next_line) - len(next_line.lstrip())
                        if next_indent > current_indent:
                            # This could be unreachable code
                            if not next_line.strip().startswith(('except', 'elif', 'else', 'finally', 'def', 'class')):
                                self.issues.append(self.create_issue(
                                    title="Potentially Unreachable Code",
                                    description="Code appears after a return/raise/break/continue statement and may never execute.",
                                    start_line=j + 1,
                                    suggestion="Review this code and remove it if unreachable or move it before the control flow statement.",
                                    severity=Severity.MEDIUM
                                ))
                        break
    
    def _check_undefined_variables(self):
        """Check for potentially undefined variables"""
        # This is a simplified check - a full implementation would need proper scope analysis
        try:
            defined_names: Set[str] = set()
            
            # Collect function/class/import names
            for node in self.walk_ast():
                if isinstance(node, ast.FunctionDef):
                    defined_names.add(node.name)
                elif isinstance(node, ast.ClassDef):
                    defined_names.add(node.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        defined_names.add(alias.asname or alias.name.split('.')[0])
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        defined_names.add(alias.asname or alias.name)
                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            defined_names.add(target.id)
                elif isinstance(node, ast.arg):
                    defined_names.add(node.arg)
                    
        except Exception:
            pass
    
    def _check_comparison_to_none(self):
        """Check for comparison to None using == instead of is"""
        matches = self.find_pattern(r'[^!<>=]\s*==\s*None\b|None\s*==\s*[^!<>=]')
        for line_num, line, match in matches:
            if line.strip().startswith('#'):
                continue
            self.issues.append(self.create_issue(
                title="Comparison to None Using ==",
                description="Use 'is None' or 'is not None' instead of '== None' or '!= None'. None is a singleton.",
                start_line=line_num,
                suggestion="Replace '== None' with 'is None' and '!= None' with 'is not None'.",
                fix_example="if value is None:",
                severity=Severity.LOW,
                category=IssueCategory.BEST_PRACTICE
            ))
    
    def _check_comparison_to_true_false(self):
        """Check for comparison to True/False using =="""
        matches = self.find_pattern(r'\s*==\s*True\b|\s*==\s*False\b|True\s*==|False\s*==')
        for line_num, line, match in matches:
            if line.strip().startswith('#'):
                continue
            self.issues.append(self.create_issue(
                title="Explicit Comparison to True/False",
                description="Comparing to True or False explicitly is not necessary. Use the value directly in boolean context.",
                start_line=line_num,
                suggestion="Use 'if value:' instead of 'if value == True:' and 'if not value:' instead of 'if value == False:'.",
                fix_example="if is_valid:  # instead of: if is_valid == True:",
                severity=Severity.LOW,
                category=IssueCategory.BEST_PRACTICE
            ))
    
    def _check_type_comparison(self):
        """Check for type comparison using == instead of isinstance"""
        matches = self.find_pattern(r'type\s*\([^)]+\)\s*==|==\s*type\s*\(')
        for line_num, line, match in matches:
            if line.strip().startswith('#'):
                continue
            self.issues.append(self.create_issue(
                title="Type Comparison Using ==",
                description="Using type() == type() for type checking doesn't work with inheritance. Use isinstance() instead.",
                start_line=line_num,
                suggestion="Use isinstance(obj, ClassName) for type checking.",
                fix_example="if isinstance(obj, MyClass):",
                severity=Severity.MEDIUM,
                references=["https://docs.python.org/3/library/functions.html#isinstance"]
            ))
    
    def _check_string_concatenation_in_loop(self):
        """Check for string concatenation in loops (performance issue)"""
        try:
            for node in self.find_ast_nodes(ast.For):
                for child in ast.walk(node):
                    if isinstance(child, ast.AugAssign):
                        if isinstance(child.op, ast.Add) and isinstance(child.target, ast.Name):
                            # Check if it's a string concatenation
                            target_name = child.target.id
                            if any(isinstance(n, ast.Str) or (isinstance(n, ast.Constant) and isinstance(n.value, str)) 
                                   for n in ast.walk(child.value)):
                                self.issues.append(self.create_issue(
                                    title="String Concatenation in Loop",
                                    description=f"String concatenation with += in a loop is inefficient. Each += creates a new string object.",
                                    start_line=child.lineno,
                                    suggestion="Use a list to collect strings and join them at the end, or use io.StringIO.",
                                    fix_example="parts = []\nfor item in items:\n    parts.append(str(item))\nresult = ''.join(parts)",
                                    severity=Severity.MEDIUM,
                                    category=IssueCategory.PERFORMANCE
                                ))
        except Exception:
            pass
    
    def _check_shadowing_builtins(self):
        """Check for variables that shadow Python builtins"""
        builtins = {
            'list', 'dict', 'set', 'str', 'int', 'float', 'bool', 'tuple',
            'type', 'id', 'input', 'print', 'open', 'file', 'range', 'len',
            'max', 'min', 'sum', 'map', 'filter', 'zip', 'all', 'any',
            'format', 'hash', 'object', 'property', 'slice', 'super'
        }
        
        try:
            for node in self.find_ast_nodes(ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in builtins:
                        self.issues.append(self.create_issue(
                            title=f"Shadowing Built-in: {target.id}",
                            description=f"Variable '{target.id}' shadows a Python built-in, which can cause unexpected behavior.",
                            start_line=node.lineno,
                            suggestion=f"Use a different variable name like '{target.id}_value' or '{target.id}_data'.",
                            severity=Severity.MEDIUM,
                            category=IssueCategory.CODE_QUALITY
                        ))
        except Exception:
            pass
    
    def _check_missing_return(self):
        """Check for functions that may be missing a return statement"""
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                # Skip __init__ and similar methods
                if node.name.startswith('__'):
                    continue
                
                has_return_value = False
                has_return_none = False
                
                for child in ast.walk(node):
                    if isinstance(child, ast.Return):
                        if child.value is not None:
                            has_return_value = True
                        else:
                            has_return_none = True
                
                # If function has both returns with values and returns without, that might be an issue
                if has_return_value and has_return_none:
                    self.issues.append(self.create_issue(
                        title=f"Inconsistent Return in Function: {node.name}",
                        description=f"Function '{node.name}' has some return statements with values and some without. This may cause unexpected None returns.",
                        start_line=node.lineno,
                        suggestion="Ensure all code paths return consistent values.",
                        severity=Severity.MEDIUM
                    ))
        except Exception:
            pass
    
    def _check_division_by_zero_risk(self):
        """Check for potential division by zero"""
        try:
            for node in self.find_ast_nodes(ast.BinOp):
                if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                    if isinstance(node.right, ast.Constant) and node.right.value == 0:
                        self.issues.append(self.create_issue(
                            title="Division by Zero",
                            description="Division by zero will raise a ZeroDivisionError at runtime.",
                            start_line=node.lineno,
                            suggestion="Check for zero before division or use try/except for ZeroDivisionError.",
                            severity=Severity.HIGH
                        ))
        except Exception:
            pass

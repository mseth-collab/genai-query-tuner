"""
Best practices and code quality rules
"""

import ast
import re
from typing import List
from .base_rule import BaseRule, RuleResult
from ..models import Issue, Severity, IssueCategory


class BestPracticesRules(BaseRule):
    """Collection of best practice rules"""
    
    RULE_ID = "BP"
    RULE_NAME = "Best Practices Rules"
    DESCRIPTION = "Detect violations of Python best practices and coding standards"
    SEVERITY = Severity.LOW
    CATEGORY = IssueCategory.BEST_PRACTICE
    
    def check(self) -> RuleResult:
        """Run all best practice checks"""
        self.issues = []
        
        self._check_missing_docstrings()
        self._check_too_many_arguments()
        self._check_too_long_functions()
        self._check_magic_numbers()
        self._check_import_order()
        self._check_wildcard_imports()
        self._check_print_statements()
        self._check_todo_fixme_comments()
        self._check_complex_conditionals()
        self._check_nested_loops_depth()
        self._check_unused_imports()
        self._check_duplicate_code_patterns()
        self._check_missing_type_hints()
        
        return RuleResult(issues=self.issues, passed=len(self.issues) == 0)
    
    def _check_missing_docstrings(self):
        """Check for missing docstrings in public functions and classes"""
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                # Skip private/magic methods
                if node.name.startswith('_'):
                    continue
                    
                # Check if first statement is a docstring
                has_docstring = (
                    node.body and 
                    isinstance(node.body[0], ast.Expr) and 
                    isinstance(node.body[0].value, (ast.Str, ast.Constant))
                )
                
                if not has_docstring:
                    self.issues.append(self.create_issue(
                        title=f"Missing Docstring: {node.name}()",
                        description=f"Public function '{node.name}' is missing a docstring.",
                        start_line=node.lineno,
                        suggestion="Add a docstring describing the function's purpose, arguments, and return value.",
                        fix_example='def func(arg):\n    """Description of function.\n    \n    Args:\n        arg: Description of arg\n    """',
                        severity=Severity.INFO,
                        category=IssueCategory.MAINTAINABILITY
                    ))
            
            for node in self.find_ast_nodes(ast.ClassDef):
                if node.name.startswith('_'):
                    continue
                    
                has_docstring = (
                    node.body and 
                    isinstance(node.body[0], ast.Expr) and 
                    isinstance(node.body[0].value, (ast.Str, ast.Constant))
                )
                
                if not has_docstring:
                    self.issues.append(self.create_issue(
                        title=f"Missing Docstring: {node.name} class",
                        description=f"Public class '{node.name}' is missing a docstring.",
                        start_line=node.lineno,
                        suggestion="Add a docstring describing the class's purpose and usage.",
                        severity=Severity.INFO,
                        category=IssueCategory.MAINTAINABILITY
                    ))
        except Exception:
            pass
    
    def _check_too_many_arguments(self):
        """Check for functions with too many arguments"""
        MAX_ARGS = 5
        
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                args = node.args
                num_args = len(args.args) + len(args.kwonlyargs)
                
                # Exclude 'self' and 'cls'
                if args.args and args.args[0].arg in ('self', 'cls'):
                    num_args -= 1
                
                if num_args > MAX_ARGS:
                    self.issues.append(self.create_issue(
                        title=f"Too Many Arguments: {node.name}() has {num_args} parameters",
                        description=f"Function '{node.name}' has {num_args} parameters (max recommended: {MAX_ARGS}). This makes the function harder to use and test.",
                        start_line=node.lineno,
                        suggestion="Consider grouping related parameters into a dataclass or dictionary, or breaking the function into smaller functions.",
                        severity=Severity.MEDIUM,
                        category=IssueCategory.MAINTAINABILITY
                    ))
        except Exception:
            pass
    
    def _check_too_long_functions(self):
        """Check for functions that are too long"""
        MAX_LINES = 50
        
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                if hasattr(node, 'end_lineno'):
                    func_lines = node.end_lineno - node.lineno + 1
                    if func_lines > MAX_LINES:
                        self.issues.append(self.create_issue(
                            title=f"Long Function: {node.name}() is {func_lines} lines",
                            description=f"Function '{node.name}' is {func_lines} lines long (max recommended: {MAX_LINES}). Long functions are harder to understand and maintain.",
                            start_line=node.lineno,
                            end_line=node.end_lineno,
                            suggestion="Consider breaking this function into smaller, more focused functions.",
                            severity=Severity.LOW,
                            category=IssueCategory.MAINTAINABILITY
                        ))
        except Exception:
            pass
    
    def _check_magic_numbers(self):
        """Check for magic numbers in code"""
        try:
            for node in self.find_ast_nodes(ast.Constant):
                if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                    # Skip common acceptable values
                    if node.value in (0, 1, 2, -1, 100, 1000, 0.0, 1.0, 0.5):
                        continue
                    
                    # Check if it's not a simple assignment
                    line = self.get_line(node.lineno)
                    
                    # Skip if it's defining a constant (all caps variable name)
                    if re.match(r'^\s*[A-Z_]+\s*=', line):
                        continue
                    
                    # Skip if it's in a range() call
                    if 'range(' in line:
                        continue
                    
                    # Report magic numbers in comparisons and calculations
                    if '>' in line or '<' in line or '==' in line or '+' in line or '-' in line or '*' in line:
                        self.issues.append(self.create_issue(
                            title=f"Magic Number: {node.value}",
                            description=f"Magic number {node.value} found. Magic numbers make code harder to understand and maintain.",
                            start_line=node.lineno,
                            suggestion="Define the number as a named constant to explain its purpose.",
                            fix_example=f"MAX_RETRIES = {node.value}  # then use MAX_RETRIES",
                            severity=Severity.INFO
                        ))
        except Exception:
            pass
    
    def _check_import_order(self):
        """Check for proper import ordering"""
        import_lines = []
        
        try:
            for node in self.walk_ast():
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    import_lines.append((node.lineno, node))
            
            # Check for imports after non-import code
            last_import_line = 0
            for line_no, node in import_lines:
                if line_no > last_import_line + 5:  # Allow some gap for comments
                    # Check if there's code between
                    for i in range(last_import_line + 1, line_no):
                        line = self.get_line(i).strip()
                        if line and not line.startswith('#') and not line.startswith('"""') and not line.startswith("'''"):
                            if not any(kw in line for kw in ['import', 'from', '@']):
                                self.issues.append(self.create_issue(
                                    title="Import Not at Top of File",
                                    description="Imports should be at the top of the file, grouped by standard library, third-party, and local imports.",
                                    start_line=line_no,
                                    suggestion="Move all imports to the top of the file after the module docstring.",
                                    severity=Severity.LOW
                                ))
                                break
                last_import_line = line_no
        except Exception:
            pass
    
    def _check_wildcard_imports(self):
        """Check for wildcard imports"""
        try:
            for node in self.find_ast_nodes(ast.ImportFrom):
                for alias in node.names:
                    if alias.name == '*':
                        self.issues.append(self.create_issue(
                            title=f"Wildcard Import: from {node.module} import *",
                            description="Wildcard imports pollute the namespace and make it unclear which names are present.",
                            start_line=node.lineno,
                            suggestion="Import only the specific names you need.",
                            fix_example=f"from {node.module} import specific_name",
                            severity=Severity.MEDIUM
                        ))
        except Exception:
            pass
    
    def _check_print_statements(self):
        """Check for print statements (should use logging in production)"""
        try:
            for node in self.find_ast_nodes(ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == 'print':
                    self.issues.append(self.create_issue(
                        title="Print Statement Found",
                        description="Print statements should be replaced with proper logging in production code.",
                        start_line=node.lineno,
                        suggestion="Use the logging module for proper log level control and output configuration.",
                        fix_example='import logging\nlogging.info("Message")',
                        severity=Severity.INFO
                    ))
        except Exception:
            pass
    
    def _check_todo_fixme_comments(self):
        """Check for TODO, FIXME, and HACK comments"""
        patterns = [
            (r'#\s*(TODO|FIXME|HACK|XXX|BUG)[:|\s]', "Pending work indicator"),
        ]
        
        for pattern, _ in patterns:
            matches = self.find_pattern(pattern, re.IGNORECASE)
            for line_num, line, match in matches:
                marker = match.group(1).upper()
                self.issues.append(self.create_issue(
                    title=f"{marker} Comment Found",
                    description=f"A {marker} comment indicates pending work that should be addressed.",
                    start_line=line_num,
                    suggestion=f"Address the {marker} item or create a ticket to track it.",
                    severity=Severity.INFO,
                    category=IssueCategory.MAINTAINABILITY
                ))
    
    def _check_complex_conditionals(self):
        """Check for overly complex conditional expressions"""
        try:
            for node in self.find_ast_nodes(ast.BoolOp):
                # Count the number of conditions
                num_conditions = len(node.values)
                
                # Also count nested BoolOps
                for value in node.values:
                    if isinstance(value, ast.BoolOp):
                        num_conditions += len(value.values) - 1
                
                if num_conditions > 3:
                    self.issues.append(self.create_issue(
                        title=f"Complex Conditional ({num_conditions} conditions)",
                        description="Complex conditionals with many conditions are hard to understand and maintain.",
                        start_line=node.lineno,
                        suggestion="Extract conditions into well-named boolean variables or a separate function.",
                        fix_example="is_valid_user = has_permission and is_active and not is_banned\nif is_valid_user:",
                        severity=Severity.LOW,
                        category=IssueCategory.MAINTAINABILITY
                    ))
        except Exception:
            pass
    
    def _check_nested_loops_depth(self):
        """Check for deeply nested loops"""
        MAX_DEPTH = 2
        
        def count_loop_depth(node, current_depth=0):
            max_depth = current_depth
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.For, ast.While)):
                    depth = count_loop_depth(child, current_depth + 1)
                    max_depth = max(max_depth, depth)
                else:
                    depth = count_loop_depth(child, current_depth)
                    max_depth = max(max_depth, depth)
            return max_depth
        
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                for child in ast.iter_child_nodes(node):
                    if isinstance(child, (ast.For, ast.While)):
                        depth = count_loop_depth(child, 1)
                        if depth > MAX_DEPTH:
                            self.issues.append(self.create_issue(
                                title=f"Deeply Nested Loops: {depth} levels",
                                description=f"Function '{node.name}' has {depth} levels of nested loops. Deep nesting makes code hard to understand.",
                                start_line=child.lineno,
                                suggestion="Consider extracting inner loops into separate functions or using different data structures.",
                                severity=Severity.MEDIUM,
                                category=IssueCategory.MAINTAINABILITY
                            ))
        except Exception:
            pass
    
    def _check_unused_imports(self):
        """Check for potentially unused imports"""
        try:
            imported_names = set()
            import_locations = {}
            
            for node in self.walk_ast():
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.asname or alias.name.split('.')[0]
                        imported_names.add(name)
                        import_locations[name] = node.lineno
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name != '*':
                            name = alias.asname or alias.name
                            imported_names.add(name)
                            import_locations[name] = node.lineno
            
            # Check usage (simplified)
            used_names = set()
            for node in self.walk_ast():
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    used_names.add(node.id)
                elif isinstance(node, ast.Attribute):
                    if isinstance(node.value, ast.Name):
                        used_names.add(node.value.id)
            
            unused = imported_names - used_names
            for name in unused:
                if name in import_locations:
                    self.issues.append(self.create_issue(
                        title=f"Potentially Unused Import: {name}",
                        description=f"Import '{name}' appears to be unused in this file.",
                        start_line=import_locations[name],
                        suggestion="Remove the unused import or use it where intended.",
                        severity=Severity.LOW
                    ))
        except Exception:
            pass
    
    def _check_duplicate_code_patterns(self):
        """Check for potential duplicate code patterns"""
        # Simple check for repeated lines
        line_counts = {}
        for i, line in enumerate(self.lines, 1):
            stripped = line.strip()
            if len(stripped) > 30 and not stripped.startswith('#'):
                if stripped in line_counts:
                    line_counts[stripped].append(i)
                else:
                    line_counts[stripped] = [i]
        
        for line, locations in line_counts.items():
            if len(locations) > 2:
                self.issues.append(self.create_issue(
                    title="Potential Duplicate Code",
                    description=f"This line appears {len(locations)} times in the file. Consider extracting to a function or constant.",
                    start_line=locations[0],
                    suggestion="Extract duplicate code into a reusable function or constant.",
                    severity=Severity.INFO,
                    category=IssueCategory.MAINTAINABILITY
                ))
    
    def _check_missing_type_hints(self):
        """Check for missing type hints in function signatures"""
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                # Skip private and magic methods
                if node.name.startswith('_'):
                    continue
                
                # Check for missing return type annotation
                has_return_annotation = node.returns is not None
                
                # Check for missing argument annotations
                missing_arg_annotations = []
                for arg in node.args.args:
                    if arg.arg not in ('self', 'cls') and arg.annotation is None:
                        missing_arg_annotations.append(arg.arg)
                
                if not has_return_annotation or missing_arg_annotations:
                    missing_parts = []
                    if not has_return_annotation:
                        missing_parts.append("return type")
                    if missing_arg_annotations:
                        missing_parts.append(f"parameter types for: {', '.join(missing_arg_annotations[:3])}")
                    
                    self.issues.append(self.create_issue(
                        title=f"Missing Type Hints: {node.name}()",
                        description=f"Function is missing type hints for: {', '.join(missing_parts)}.",
                        start_line=node.lineno,
                        suggestion="Add type hints for better code documentation and IDE support.",
                        fix_example="def func(name: str, count: int) -> List[str]:",
                        severity=Severity.INFO,
                        category=IssueCategory.TYPE_SAFETY
                    ))
        except Exception:
            pass

"""
Performance-related code analysis rules
"""

import ast
import re
from typing import List
from .base_rule import BaseRule, RuleResult
from ..models import Issue, Severity, IssueCategory


class PerformanceRules(BaseRule):
    """Collection of performance-related rules"""
    
    RULE_ID = "PERF"
    RULE_NAME = "Performance Rules"
    DESCRIPTION = "Detect performance issues and inefficiencies"
    SEVERITY = Severity.MEDIUM
    CATEGORY = IssueCategory.PERFORMANCE
    
    def check(self) -> RuleResult:
        """Run all performance checks"""
        self.issues = []
        
        self._check_inefficient_membership_test()
        self._check_unnecessary_list_comprehension()
        self._check_repeated_function_calls()
        self._check_inefficient_string_operations()
        self._check_global_variable_access()
        self._check_unnecessary_lambda()
        self._check_expensive_operations_in_loop()
        self._check_missing_generator_usage()
        self._check_inefficient_exception_handling()
        
        return RuleResult(issues=self.issues, passed=len(self.issues) == 0)
    
    def _check_inefficient_membership_test(self):
        """Check for membership tests on lists instead of sets"""
        try:
            for node in self.find_ast_nodes(ast.Compare):
                for op in node.ops:
                    if isinstance(op, (ast.In, ast.NotIn)):
                        for comparator in node.comparators:
                            if isinstance(comparator, ast.List) and len(comparator.elts) > 3:
                                self.issues.append(self.create_issue(
                                    title="Inefficient Membership Test on List",
                                    description="Membership testing ('in') on a list is O(n). For repeated checks, use a set instead which is O(1).",
                                    start_line=node.lineno,
                                    suggestion="Convert the list to a set for O(1) membership testing.",
                                    fix_example="ALLOWED_VALUES = {'value1', 'value2', 'value3'}\nif x in ALLOWED_VALUES:",
                                    severity=Severity.LOW
                                ))
        except Exception:
            pass
    
    def _check_unnecessary_list_comprehension(self):
        """Check for list comprehensions passed directly to functions that accept iterators"""
        iterator_funcs = ['sum', 'any', 'all', 'min', 'max', 'sorted', 'set', 'frozenset', 'tuple', 'list', 'join']
        
        try:
            for node in self.find_ast_nodes(ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in iterator_funcs:
                    if node.args and isinstance(node.args[0], ast.ListComp):
                        self.issues.append(self.create_issue(
                            title=f"Unnecessary List Comprehension in {node.func.id}()",
                            description=f"Function {node.func.id}() can accept a generator expression directly. No need to create a list first.",
                            start_line=node.lineno,
                            suggestion="Replace [x for x in iterable] with (x for x in iterable) to save memory.",
                            fix_example="sum(x*2 for x in range(100))  # instead of sum([x*2 for x in range(100)])",
                            severity=Severity.LOW
                        ))
                elif isinstance(node.func, ast.Attribute) and node.func.attr == 'join':
                    if node.args and isinstance(node.args[0], ast.ListComp):
                        self.issues.append(self.create_issue(
                            title="Unnecessary List Comprehension in join()",
                            description="str.join() can accept a generator expression directly.",
                            start_line=node.lineno,
                            suggestion="Replace [x for x in iterable] with (x for x in iterable).",
                            fix_example="' '.join(str(x) for x in items)",
                            severity=Severity.LOW
                        ))
        except Exception:
            pass
    
    def _check_repeated_function_calls(self):
        """Check for repeated expensive function calls in conditions"""
        patterns = [
            (r'len\([^)]+\)\s*[><=]+\s*\d+\s*and\s*len\([^)]+\)', "Repeated len() calls"),
            (r'\.count\([^)]+\)\s*[><=]+.*\.count\([^)]+\)', "Repeated count() calls"),
        ]
        
        for pattern, title in patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                self.issues.append(self.create_issue(
                    title=f"Repeated Function Calls: {title}",
                    description="Calling the same function multiple times in a condition is inefficient.",
                    start_line=line_num,
                    suggestion="Store the result in a variable and reuse it.",
                    fix_example="length = len(items)\nif length > 0 and length < 100:",
                    severity=Severity.LOW
                ))
    
    def _check_inefficient_string_operations(self):
        """Check for inefficient string operations"""
        # Check for repeated string concatenation
        matches = self.find_pattern(r'["\'][^"\']*["\']\s*\+\s*["\'][^"\']*["\']\s*\+\s*["\']')
        for line_num, line, match in matches:
            self.issues.append(self.create_issue(
                title="Multiple String Concatenations",
                description="Multiple string concatenations are less efficient than f-strings or join().",
                start_line=line_num,
                suggestion="Use f-strings or str.join() for better performance and readability.",
                fix_example='f"Hello {name}, you have {count} messages"',
                severity=Severity.LOW
            ))
    
    def _check_global_variable_access(self):
        """Check for frequent global variable access in functions"""
        # This is a basic check - looks for 'global' keyword usage
        matches = self.find_pattern(r'^\s*global\s+\w+')
        for line_num, line, match in matches:
            self.issues.append(self.create_issue(
                title="Global Variable Access",
                description="Using global variables can be slower than local variables and makes code harder to reason about.",
                start_line=line_num,
                suggestion="Consider passing the variable as a function parameter or encapsulating in a class.",
                severity=Severity.LOW,
                category=IssueCategory.MAINTAINABILITY
            ))
    
    def _check_unnecessary_lambda(self):
        """Check for unnecessary lambda expressions"""
        try:
            for node in self.find_ast_nodes(ast.Lambda):
                # Check if lambda just calls a function with the same arguments
                if isinstance(node.body, ast.Call):
                    call = node.body
                    if isinstance(call.func, ast.Name):
                        # Check if all lambda args are passed directly to the function
                        lambda_args = [arg.arg for arg in node.args.args]
                        call_args = [arg.id for arg in call.args if isinstance(arg, ast.Name)]
                        
                        if lambda_args == call_args and len(lambda_args) > 0:
                            self.issues.append(self.create_issue(
                                title="Unnecessary Lambda",
                                description=f"Lambda that just calls {call.func.id}() with the same arguments is unnecessary.",
                                start_line=node.lineno,
                                suggestion=f"Use {call.func.id} directly instead of lambda.",
                                fix_example=f"map({call.func.id}, items)  # instead of map(lambda x: {call.func.id}(x), items)",
                                severity=Severity.LOW
                            ))
        except Exception:
            pass
    
    def _check_expensive_operations_in_loop(self):
        """Check for expensive operations inside loops"""
        patterns = [
            (r'for\s+\w+\s+in\s+.*:.*\n\s+.*re\.compile\(', "re.compile() inside loop"),
            (r'for\s+\w+\s+in\s+.*:.*\n\s+.*open\(', "File open inside loop"),
            (r'for\s+\w+\s+in\s+.*:.*\n\s+.*\.connect\(', "Database connect inside loop"),
        ]
        
        try:
            for node in self.find_ast_nodes(ast.For):
                for child in ast.walk(node):
                    if isinstance(child, ast.Call):
                        # Check for compile() calls
                        if isinstance(child.func, ast.Attribute) and child.func.attr == 'compile':
                            self.issues.append(self.create_issue(
                                title="Pattern Compilation Inside Loop",
                                description="Compiling regular expressions inside a loop is inefficient.",
                                start_line=child.lineno,
                                suggestion="Move re.compile() outside the loop.",
                                fix_example="PATTERN = re.compile(r'...')\nfor item in items:\n    PATTERN.match(item)",
                                severity=Severity.MEDIUM
                            ))
        except Exception:
            pass
    
    def _check_missing_generator_usage(self):
        """Check for cases where generators could be used"""
        try:
            for node in self.find_ast_nodes(ast.FunctionDef):
                # Check if function builds and returns a list
                returns_list = False
                appends_to_list = False
                
                for child in ast.walk(node):
                    if isinstance(child, ast.Return):
                        if isinstance(child.value, ast.Name):
                            returns_list = True
                    elif isinstance(child, ast.Call):
                        if isinstance(child.func, ast.Attribute) and child.func.attr == 'append':
                            appends_to_list = True
                
                if returns_list and appends_to_list:
                    # Check function size
                    if hasattr(node, 'end_lineno') and node.end_lineno - node.lineno > 10:
                        self.issues.append(self.create_issue(
                            title=f"Consider Generator for {node.name}()",
                            description="Function appears to build and return a list. Consider using a generator (yield) for memory efficiency with large data sets.",
                            start_line=node.lineno,
                            suggestion="Use 'yield' instead of appending to a list if the caller iterates over results.",
                            severity=Severity.INFO
                        ))
        except Exception:
            pass
    
    def _check_inefficient_exception_handling(self):
        """Check for inefficient exception handling patterns"""
        try:
            for node in self.find_ast_nodes(ast.For):
                # Check for try/except inside loop
                for child in ast.walk(node):
                    if isinstance(child, ast.Try):
                        # Check if the entire try block is inside the loop
                        if hasattr(child, 'lineno') and hasattr(node, 'lineno'):
                            self.issues.append(self.create_issue(
                                title="Try/Except Inside Loop",
                                description="Having try/except inside a loop adds overhead for each iteration. Consider restructuring if possible.",
                                start_line=child.lineno,
                                suggestion="Consider moving the loop inside the try block or handling errors differently.",
                                severity=Severity.INFO
                            ))
                        break  # Only report once per loop
        except Exception:
            pass

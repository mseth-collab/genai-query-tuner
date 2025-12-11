"""
Security-related code analysis rules
"""

import ast
import re
from typing import List
from .base_rule import BaseRule, RuleResult
from ..models import Issue, Severity, IssueCategory


class SecurityRules(BaseRule):
    """Collection of security-related rules"""
    
    RULE_ID = "SEC"
    RULE_NAME = "Security Rules"
    DESCRIPTION = "Detect security vulnerabilities and risks"
    SEVERITY = Severity.HIGH
    CATEGORY = IssueCategory.SECURITY
    
    def check(self) -> RuleResult:
        """Run all security checks"""
        self.issues = []
        
        self._check_hardcoded_secrets()
        self._check_sql_injection()
        self._check_unsafe_yaml_load()
        self._check_unsafe_pickle()
        self._check_unsafe_eval()
        self._check_unsafe_shell_execution()
        self._check_missing_input_validation()
        self._check_unsafe_html_rendering()
        self._check_debug_mode_enabled()
        self._check_sensitive_data_logging()
        
        return RuleResult(issues=self.issues, passed=len(self.issues) == 0)
    
    def _check_hardcoded_secrets(self):
        """Check for hardcoded API keys, passwords, and secrets"""
        secret_patterns = [
            (r'(?i)(api[_-]?key|apikey)\s*=\s*["\'][^"\']{10,}["\']', "Hardcoded API key detected"),
            (r'(?i)(password|passwd|pwd)\s*=\s*["\'][^"\']+["\']', "Hardcoded password detected"),
            (r'(?i)(secret[_-]?key|secretkey)\s*=\s*["\'][^"\']{10,}["\']', "Hardcoded secret key detected"),
            (r'(?i)(access[_-]?token|auth[_-]?token)\s*=\s*["\'][^"\']{10,}["\']', "Hardcoded access token detected"),
            (r'sk-[a-zA-Z0-9]{20,}', "OpenAI API key pattern detected"),
            (r'(?i)private[_-]?key\s*=\s*["\']', "Hardcoded private key detected"),
        ]
        
        for pattern, title in secret_patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                # Skip comments and environment variable reads
                if line.strip().startswith('#') or 'os.getenv' in line or 'os.environ' in line:
                    continue
                self.issues.append(self.create_issue(
                    title=title,
                    description=f"Security vulnerability: {title.lower()}. Secrets should be stored in environment variables or secure vaults.",
                    start_line=line_num,
                    suggestion="Move this secret to environment variables using os.getenv() or a secrets manager.",
                    fix_example='api_key = os.getenv("API_KEY")',
                    severity=Severity.CRITICAL,
                    references=["https://owasp.org/www-community/vulnerabilities/Use_of_hard-coded_password"]
                ))
    
    def _check_sql_injection(self):
        """Check for potential SQL injection vulnerabilities"""
        # Look for string formatting in SQL queries
        sql_patterns = [
            (r'(?i)(execute|cursor\.execute)\s*\(\s*["\'].*%[sd]', "SQL query with string formatting"),
            (r'(?i)(execute|cursor\.execute)\s*\(\s*f["\']', "SQL query with f-string"),
            (r'(?i)(execute|cursor\.execute)\s*\(\s*["\'].*\+\s*', "SQL query with string concatenation"),
            (r'(?i)(SELECT|INSERT|UPDATE|DELETE).*%s', "Raw SQL with string formatting"),
        ]
        
        for pattern, title in sql_patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                if line.strip().startswith('#'):
                    continue
                self.issues.append(self.create_issue(
                    title=f"Potential SQL Injection: {title}",
                    description="Dynamic SQL query construction can lead to SQL injection attacks.",
                    start_line=line_num,
                    suggestion="Use parameterized queries with placeholders instead of string formatting.",
                    fix_example='cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))',
                    severity=Severity.CRITICAL,
                    references=["https://owasp.org/www-community/attacks/SQL_Injection"]
                ))
    
    def _check_unsafe_yaml_load(self):
        """Check for unsafe YAML loading"""
        matches = self.find_pattern(r'yaml\.load\s*\([^)]*\)', re.IGNORECASE)
        for line_num, line, match in matches:
            if 'safe_load' not in line and 'Loader=' not in line:
                self.issues.append(self.create_issue(
                    title="Unsafe YAML Loading",
                    description="yaml.load() without a safe Loader can execute arbitrary Python code.",
                    start_line=line_num,
                    suggestion="Use yaml.safe_load() instead of yaml.load().",
                    fix_example="data = yaml.safe_load(file)",
                    severity=Severity.CRITICAL,
                    references=["https://pyyaml.org/wiki/PyYAMLDocumentation"]
                ))
    
    def _check_unsafe_pickle(self):
        """Check for unsafe pickle usage"""
        matches = self.find_pattern(r'pickle\.(load|loads)\s*\(', re.IGNORECASE)
        for line_num, line, match in matches:
            self.issues.append(self.create_issue(
                title="Unsafe Pickle Deserialization",
                description="pickle.load/loads can execute arbitrary code and should not be used with untrusted data.",
                start_line=line_num,
                suggestion="Avoid pickle for untrusted data. Use JSON or other safe serialization formats.",
                fix_example="data = json.load(file)",
                severity=Severity.HIGH,
                references=["https://docs.python.org/3/library/pickle.html#pickle-security"]
            ))
    
    def _check_unsafe_eval(self):
        """Check for unsafe eval/exec usage"""
        eval_matches = self.find_pattern(r'\beval\s*\(')
        exec_matches = self.find_pattern(r'\bexec\s*\(')
        
        for line_num, line, match in eval_matches + exec_matches:
            if line.strip().startswith('#'):
                continue
            func_name = "eval" if "eval" in match.group() else "exec"
            self.issues.append(self.create_issue(
                title=f"Dangerous Use of {func_name}()",
                description=f"{func_name}() can execute arbitrary code and is a major security risk.",
                start_line=line_num,
                suggestion=f"Avoid using {func_name}(). Use ast.literal_eval() for safe literal evaluation or find alternative approaches.",
                fix_example="data = ast.literal_eval(user_input)  # Only for literals",
                severity=Severity.CRITICAL,
                references=["https://bandit.readthedocs.io/en/latest/blacklists/blacklist_calls.html"]
            ))
    
    def _check_unsafe_shell_execution(self):
        """Check for unsafe shell command execution"""
        patterns = [
            (r'os\.system\s*\(', "os.system()"),
            (r'subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True', "subprocess with shell=True"),
            (r'commands\.(getoutput|getstatusoutput)\s*\(', "commands module"),
        ]
        
        for pattern, func_name in patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                if line.strip().startswith('#'):
                    continue
                self.issues.append(self.create_issue(
                    title=f"Unsafe Shell Execution: {func_name}",
                    description="Shell command execution with user input can lead to command injection.",
                    start_line=line_num,
                    suggestion="Use subprocess with a list of arguments and shell=False.",
                    fix_example='subprocess.run(["ls", "-l", path], shell=False)',
                    severity=Severity.HIGH,
                    references=["https://owasp.org/www-community/attacks/Command_Injection"]
                ))
    
    def _check_missing_input_validation(self):
        """Check for potential missing input validation in web contexts"""
        patterns = [
            (r'request\.(form|args|values)\[["\'][^"\']+["\']\]', "Direct request parameter access"),
            (r'request\.get_json\(\)', "JSON request body access"),
        ]
        
        for pattern, title in patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                # Check if there's validation nearby
                context = self.get_lines(max(1, line_num - 3), line_num + 3)
                if 'validate' not in context.lower() and 'sanitize' not in context.lower():
                    self.issues.append(self.create_issue(
                        title=f"Potential Missing Input Validation: {title}",
                        description="User input should be validated before use to prevent injection attacks.",
                        start_line=line_num,
                        suggestion="Add input validation and sanitization before using request data.",
                        severity=Severity.MEDIUM,
                        references=["https://owasp.org/www-project-web-security-testing-guide/"]
                    ))
    
    def _check_unsafe_html_rendering(self):
        """Check for unsafe HTML rendering (XSS)"""
        patterns = [
            (r'unsafe_allow_html\s*=\s*True', "Streamlit unsafe_allow_html=True"),
            (r'Markup\s*\([^)]*\+', "Flask Markup with concatenation"),
            (r'\.html\s*\([^)]*\+', "HTML with string concatenation"),
        ]
        
        for pattern, title in patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                self.issues.append(self.create_issue(
                    title=f"Potential XSS Vulnerability: {title}",
                    description="Rendering unescaped HTML can lead to Cross-Site Scripting (XSS) attacks.",
                    start_line=line_num,
                    suggestion="Ensure user input is properly escaped before rendering as HTML.",
                    severity=Severity.MEDIUM,
                    references=["https://owasp.org/www-community/attacks/xss/"]
                ))
    
    def _check_debug_mode_enabled(self):
        """Check for debug mode enabled in production code"""
        patterns = [
            (r'debug\s*=\s*True', "Debug mode enabled"),
            (r'DEBUG\s*=\s*True', "DEBUG flag set to True"),
            (r'\.run\s*\([^)]*debug\s*=\s*True', "Flask debug mode in run()"),
        ]
        
        for pattern, title in patterns:
            matches = self.find_pattern(pattern, re.IGNORECASE)
            for line_num, line, match in matches:
                if line.strip().startswith('#'):
                    continue
                self.issues.append(self.create_issue(
                    title=f"Debug Mode Enabled: {title}",
                    description="Debug mode should be disabled in production as it can expose sensitive information.",
                    start_line=line_num,
                    suggestion="Use environment variables to control debug mode and ensure it's disabled in production.",
                    fix_example='debug = os.getenv("DEBUG", "False").lower() == "true"',
                    severity=Severity.MEDIUM,
                    references=["https://owasp.org/www-project-web-security-testing-guide/"]
                ))
    
    def _check_sensitive_data_logging(self):
        """Check for sensitive data being logged"""
        patterns = [
            (r'(?i)(log|print|logger)\s*\([^)]*password', "Password in log statement"),
            (r'(?i)(log|print|logger)\s*\([^)]*api[_-]?key', "API key in log statement"),
            (r'(?i)(log|print|logger)\s*\([^)]*secret', "Secret in log statement"),
            (r'(?i)(log|print|logger)\s*\([^)]*token', "Token in log statement"),
        ]
        
        for pattern, title in patterns:
            matches = self.find_pattern(pattern)
            for line_num, line, match in matches:
                if line.strip().startswith('#'):
                    continue
                self.issues.append(self.create_issue(
                    title=f"Sensitive Data in Logs: {title}",
                    description="Logging sensitive information can expose credentials in log files.",
                    start_line=line_num,
                    suggestion="Remove sensitive data from log statements or mask them appropriately.",
                    severity=Severity.HIGH,
                    references=["https://owasp.org/www-community/vulnerabilities/Insufficient_Logging"]
                ))

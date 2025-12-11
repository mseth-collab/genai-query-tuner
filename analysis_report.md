# Code Analysis Report

## Summary

- **Repository:** `/workspace`
- **Files analyzed:** 17
- **Analysis time:** 0.26s
- **Total issues:** 17

### Issues by Severity

| Severity | Count |
|----------|-------|
| Critical | 2 |
| High | 1 |
| Medium | 14 |
| Low | 0 |
| Info | 0 |

### Issues by Category

| Category | Count |
|----------|-------|
| Security | 6 |
| Bug | 10 |
| Maintainability | 1 |

---

## Detailed Issues

### 📁 `security_rules.py`
*/workspace/code_issue_finder/rules/security_rules.py*

#### 🔴 [SEC] Potential SQL Injection: Raw SQL with string formatting
**Line 72** | Severity: `critical` | Category: `security`

> Dynamic SQL query construction can lead to SQL injection attacks.

**Code:**
```python
            (r'(?i)(SELECT|INSERT|UPDATE|DELETE).*%s', "Raw SQL with string formatting"),
```

💡 **Suggestion:** Use parameterized queries with placeholders instead of string formatting.

**Fix example:**
```python
cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
```

---

#### 🔴 [SEC] Unsafe YAML Loading
**Line 97** | Severity: `critical` | Category: `security`

> yaml.load() without a safe Loader can execute arbitrary Python code.

**Code:**
```python
                    description="yaml.load() without a safe Loader can execute arbitrary Python code.",
```

💡 **Suggestion:** Use yaml.safe_load() instead of yaml.load().

**Fix example:**
```python
data = yaml.safe_load(file)
```

---

#### 🟠 [SEC] Unsafe Shell Execution: os.system()
**Line 141** | Severity: `high` | Category: `security`

> Shell command execution with user input can lead to command injection.

**Code:**
```python
            (r'os\.system\s*\(', "os.system()"),
```

💡 **Suggestion:** Use subprocess with a list of arguments and shell=False.

**Fix example:**
```python
subprocess.run(["ls", "-l", path], shell=False)
```

---

#### 🟡 [SEC] Potential XSS Vulnerability: Streamlit unsafe_allow_html=True
**Line 186** | Severity: `medium` | Category: `security`

> Rendering unescaped HTML can lead to Cross-Site Scripting (XSS) attacks.

**Code:**
```python
            (r'unsafe_allow_html\s*=\s*True', "Streamlit unsafe_allow_html=True"),
```

💡 **Suggestion:** Ensure user input is properly escaped before rendering as HTML.

---

### 📁 `app.py`
*/workspace/app.py*

#### 🟡 [SEC] Potential XSS Vulnerability: Streamlit unsafe_allow_html=True
**Line 39** | Severity: `medium` | Category: `security`

> Rendering unescaped HTML can lead to Cross-Site Scripting (XSS) attacks.

**Code:**
```python
""", unsafe_allow_html=True)
```

💡 **Suggestion:** Ensure user input is properly escaped before rendering as HTML.

---

#### 🟡 [SEC] Potential XSS Vulnerability: Streamlit unsafe_allow_html=True
**Line 215** | Severity: `medium` | Category: `security`

> Rendering unescaped HTML can lead to Cross-Site Scripting (XSS) attacks.

**Code:**
```python
""", unsafe_allow_html=True)
```

💡 **Suggestion:** Ensure user input is properly escaped before rendering as HTML.

---

### 📁 `analyzer.py`
*/workspace/code_issue_finder/analyzer.py*

#### 🟡 [BUG] Potentially Unreachable Code
**Line 77** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
                rule_id="ANALYZER-001",
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

#### 🟡 [BUG] Potentially Unreachable Code
**Line 182** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
            repo_path=str(Path(file_paths[0]).parent) if file_paths else "",
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

#### 🟡 [BUG] Potentially Unreachable Code
**Line 199** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
            "files_analyzed": result.files_analyzed,
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

### 📁 `models.py`
*/workspace/code_issue_finder/models.py*

#### 🟡 [BUG] Potentially Unreachable Code
**Line 92** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
            "rule_id": self.rule_id,
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

### 📁 `base_rule.py`
*/workspace/code_issue_finder/rules/base_rule.py*

#### 🟡 [BP] Too Many Arguments: create_issue() has 9 parameters
**Line 55** | Severity: `medium` | Category: `maintainability`

> Function 'create_issue' has 9 parameters (max recommended: 5). This makes the function harder to use and test.

**Code:**
```python
    def create_issue(
```

💡 **Suggestion:** Consider grouping related parameters into a dataclass or dictionary, or breaking the function into smaller functions.

---

#### 🟡 [BUG] Potentially Unreachable Code
**Line 75** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
            rule_id=self.RULE_ID,
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

### 📁 `bug_rules.py`
*/workspace/code_issue_finder/rules/bug_rules.py*

#### 🟡 [BUG] Type Comparison Using ==
**Line 212** | Severity: `medium` | Category: `bug`

> Using type() == type() for type checking doesn't work with inheritance. Use isinstance() instead.

**Code:**
```python
                description="Using type() == type() for type checking doesn't work with inheritance. Use isinstance() instead.",
```

💡 **Suggestion:** Use isinstance(obj, ClassName) for type checking.

**Fix example:**
```python
if isinstance(obj, MyClass):
```

---

### 📁 `scanner.py`
*/workspace/code_issue_finder/scanner.py*

#### 🟡 [BUG] Potentially Unreachable Code
**Line 144** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
                repo_path=path,
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

#### 🟡 [BUG] Potentially Unreachable Code
**Line 186** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
            "total_files": len(python_files),
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

### 📁 `query_optimizer.py`
*/workspace/query_optimizer.py*

#### 🟡 [BUG] Potentially Unreachable Code
**Line 100** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
                'error': f"Error analyzing query: {str(e)}",
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---

#### 🟡 [BUG] Potentially Unreachable Code
**Line 153** | Severity: `medium` | Category: `bug`

> Code appears after a return/raise/break/continue statement and may never execute.

**Code:**
```python
            'original_length': len(original),
```

💡 **Suggestion:** Review this code and remove it if unreachable or move it before the control flow statement.

---


*Report generated: 2025-12-11 16:35:15*
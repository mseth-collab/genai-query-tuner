"""Sample SQL queries for testing the optimizer"""

SAMPLE_QUERIES = {
    "Slow Join Query": """
SELECT * 
FROM orders o, customers c, products p
WHERE o.customer_id = c.id 
AND o.product_id = p.id
AND o.order_date > '2023-01-01'
""",
    
    "Missing Index": """
SELECT customer_name, COUNT(*) as order_count
FROM orders
WHERE status = 'completed'
AND order_date BETWEEN '2023-01-01' AND '2023-12-31'
GROUP BY customer_name
ORDER BY order_count DESC
""",
    
    "N+1 Query Problem": """
SELECT * FROM users WHERE status = 'active';
-- Then for each user:
-- SELECT * FROM orders WHERE user_id = ?;
""",
    
    "Subquery Optimization": """
SELECT employee_name, salary
FROM employees
WHERE salary > (SELECT AVG(salary) FROM employees)
AND department_id IN (SELECT id FROM departments WHERE location = 'NY')
""",
    
    "SELECT * Problem": """
SELECT *
FROM large_table
WHERE created_at > DATE_SUB(NOW(), INTERVAL 30 DAY)
LIMIT 1000
""",
    
    "Complex Healthcare Query": """
SELECT p.patient_id, p.first_name, p.last_name, 
       d.diagnosis_code, v.visit_date, t.treatment_name
FROM patients p
INNER JOIN visits v ON p.patient_id = v.patient_id
INNER JOIN diagnoses d ON v.visit_id = d.visit_id
LEFT JOIN treatments t ON d.diagnosis_id = t.diagnosis_id
WHERE v.visit_date >= '2024-01-01'
AND d.diagnosis_code LIKE 'E11%'
ORDER BY v.visit_date DESC
""",
    
    "Financial Audit Query": """
SELECT t.transaction_id, t.amount, t.transaction_date,
       a.account_number, c.customer_name, t.status
FROM transactions t, accounts a, customers c
WHERE t.account_id = a.account_id
AND a.customer_id = c.customer_id
AND t.amount > 10000
AND t.transaction_date >= '2024-01-01'
AND t.status IN ('pending', 'review')
"""
}

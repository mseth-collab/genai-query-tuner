"""
Query Optimizer Module
Uses OpenAI API to analyze and optimize SQL queries
"""
from openai import OpenAI
from config import Config
import sqlparse
from typing import Dict, Tuple

class QueryOptimizer:
    """AI-powered SQL Query Optimizer"""
    
    def __init__(self):
        """Initialize the optimizer with OpenAI client"""
        Config.validate()
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.OPENAI_MODEL
    
    def format_query(self, query: str) -> str:
        """Format SQL query for better readability"""
        try:
            formatted = sqlparse.format(
                query,
                reindent=True,
                keyword_case='upper'
            )
            return formatted
        except Exception as e:
            return query
    
    def analyze_query(self, query: str) -> Dict[str, str]:
        """
        Analyze SQL query and provide optimization suggestions
        
        Args:
            query: SQL query string to analyze
            
        Returns:
            Dictionary with analysis results
        """
        
        system_prompt = """You are an expert SQL query optimizer with deep knowledge of:
- Database performance tuning
- Index optimization
- Query execution plans
- Best practices for MySQL, PostgreSQL, SQL Server, and Oracle

Analyze SQL queries and provide:
1. Performance issues identified
2. Optimized query version
3. Specific recommendations
4. Expected performance improvement

Be specific and technical. Focus on real-world optimizations."""

        user_prompt = f"""Analyze this SQL query and provide optimization suggestions:

```sql
{query}
```

Provide your response in this exact format:

**ISSUES FOUND:**
[List specific performance issues with the query]

**OPTIMIZED QUERY:**
```sql
[Provide the optimized version]
```

**RECOMMENDATIONS:**
[Provide numbered recommendations for improvements]

**PERFORMANCE IMPACT:**
[Estimate performance improvement percentage and explain why]
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=Config.TEMPERATURE,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            
            # Parse the response
            result = self._parse_response(content)
            result['formatted_original'] = self.format_query(query)
            
            return result
            
        except Exception as e:
            return {
                'error': f"Error analyzing query: {str(e)}",
                'formatted_original': self.format_query(query)
            }
    
    def _parse_response(self, content: str) -> Dict[str, str]:
        """Parse the AI response into structured data"""
        result = {
            'issues': '',
            'optimized_query': '',
            'recommendations': '',
            'performance_impact': ''
        }
        
        sections = {
            'ISSUES FOUND:': 'issues',
            'OPTIMIZED QUERY:': 'optimized_query',
            'RECOMMENDATIONS:': 'recommendations',
            'PERFORMANCE IMPACT:': 'performance_impact'
        }
        
        current_section = None
        lines = content.split('\n')
        
        for line in lines:
            # Check if line starts a new section
            for marker, key in sections.items():
                if marker in line:
                    current_section = key
                    break
            else:
                # Add line to current section
                if current_section:
                    result[current_section] += line + '\n'
        
        # Clean up the optimized query (remove markdown code blocks)
        if result['optimized_query']:
            result['optimized_query'] = result['optimized_query'].replace('```sql', '').replace('```', '').strip()
            result['optimized_query'] = self.format_query(result['optimized_query'])
        
        return result
    
    def compare_queries(self, original: str, optimized: str) -> Dict[str, any]:
        """
        Compare original and optimized queries
        
        Args:
            original: Original SQL query
            optimized: Optimized SQL query
            
        Returns:
            Comparison metrics
        """
        return {
            'original_length': len(original),
            'optimized_length': len(optimized),
            'length_diff': len(original) - len(optimized),
            'original_lines': len(original.split('\n')),
            'optimized_lines': len(optimized.split('\n'))
        }

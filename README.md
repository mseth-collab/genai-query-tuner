# 🔧 GenAI SQL Query Tuner

An AI-powered SQL query optimizer that uses **OpenAI GPT-4** to analyze and optimize database queries. Perfect for consulting teams working with healthcare, finance, audit, and other data-intensive industries.

[![Deploy to Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/)

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![Streamlit](https://img.shields.io/badge/streamlit-1.29+-red.svg)
![OpenAI](https://img.shields.io/badge/openai-GPT--4-green.svg)

## 🌟 Features

- **AI-Powered Analysis**: Uses GPT-4 to identify performance issues
- **Query Optimization**: Automatically rewrites queries for better performance
- **Detailed Recommendations**: Get specific suggestions for indexes, joins, and query structure
- **Before/After Comparison**: Visual side-by-side comparison
- **Sample Queries**: Pre-loaded examples from healthcare, finance, and audit domains
- **Easy-to-Use Interface**: Clean Streamlit web interface

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

### Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd genai-query-tuner
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   
   # Windows
   .\venv\Scripts\activate
   
   # Mac/Linux
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your API key:**
   
   Copy the example environment file:
   ```bash
   copy .env.example .env
   ```
   
   Edit `.env` and add your OpenAI API key:
   ```
   OPENAI_API_KEY=sk-your-actual-api-key-here
   OPENAI_MODEL=gpt-4o
   ```

5. **Run the application:**
   ```bash
   streamlit run app.py
   ```

6. **Open in browser:**
   
   The app will automatically open at `http://localhost:8501`

## 📖 How to Use

### Option 1: Use Sample Queries

1. Click any sample query in the left sidebar
2. Click "🔍 Analyze & Optimize"
3. View results in the tabs: Issues, Optimized Query, Recommendations, Impact

### Option 2: Paste Your Own Query

1. Paste your SQL query in the input box
2. Click "🔍 Analyze & Optimize"
3. Review the AI-generated optimization suggestions

### Option 3: Test with These Examples

**Slow Join Query:**
```sql
SELECT * 
FROM orders o, customers c, products p
WHERE o.customer_id = c.id 
AND o.product_id = p.id
AND o.order_date > '2023-01-01'
```

**Healthcare Query:**
```sql
SELECT p.patient_id, p.first_name, p.last_name, 
       d.diagnosis_code, v.visit_date, t.treatment_name
FROM patients p
INNER JOIN visits v ON p.patient_id = v.patient_id
INNER JOIN diagnoses d ON v.visit_id = d.visit_id
LEFT JOIN treatments t ON d.diagnosis_id = t.diagnosis_id
WHERE v.visit_date >= '2024-01-01'
AND d.diagnosis_code LIKE 'E11%'
ORDER BY v.visit_date DESC
```

## 🎯 Use Cases

### For Consulting Teams

- **Client Demos**: Show AI-powered query optimization in action
- **Database Audits**: Identify slow queries in client systems
- **Training**: Teach best practices for SQL optimization
- **Presentations**: Before/after comparisons for stakeholders

### Industry-Specific Applications

- **Healthcare**: Optimize patient record queries, EHR systems
- **Finance**: Improve transaction processing, audit queries
- **Audit**: Faster compliance checks, data validation
- **E-commerce**: Product catalog, order processing optimization

## 📁 Project Structure

```
genai-query-tuner/
├── app.py                  # Main Streamlit application
├── query_optimizer.py      # AI query optimization logic
├── config.py              # Configuration settings
├── sample_queries.py      # Pre-loaded example queries
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
├── .gitignore            # Git ignore rules
└── README.md             # This file
```

## 🔧 Configuration

Edit `config.py` to customize:

- **OPENAI_MODEL**: Change AI model (default: `gpt-4o`)
- **TEMPERATURE**: Adjust creativity (0.0-1.0, default: 0.3)
- **MAX_QUERY_LENGTH**: Maximum query size
- **APP_TITLE**: Application title

## 💡 How It Works

1. **Input**: User provides SQL query
2. **Analysis**: GPT-4 analyzes query structure and performance
3. **Optimization**: AI rewrites query with best practices
4. **Explanation**: Detailed breakdown of improvements
5. **Comparison**: Side-by-side before/after view

## 🛠️ Troubleshooting

### "OPENAI_API_KEY not found"
- Make sure `.env` file exists in the project root
- Verify your API key is correct
- Restart the application after editing `.env`

### "Module not found" errors
- Activate your virtual environment
- Run `pip install -r requirements.txt` again

### "Connection error"
- Check your internet connection
- Verify your OpenAI API key is valid and has credits
- Check if you're behind a proxy/firewall

## 🎓 For Beginners

### What is SQL Query Optimization?

SQL query optimization improves database performance by:
- Reducing execution time
- Minimizing resource usage
- Using proper indexes
- Avoiding common pitfalls

### What does this tool do?

This tool uses AI to:
1. **Identify** performance issues in your SQL
2. **Suggest** specific improvements
3. **Rewrite** the query with best practices
4. **Explain** why changes improve performance

### Do I need to know SQL?

Basic SQL knowledge helps, but the tool explains everything clearly. Great for learning SQL optimization!

## 📊 Expected Results

**Performance Improvements:**
- 30-70% faster query execution (typical)
- Reduced database load
- Better scalability
- Cleaner, more maintainable code

## 🚀 Next Steps

**Enhance the application:**
1. Add database connection to test queries live
2. Include query execution plan visualization
3. Compare multiple optimization strategies
4. Add support for different SQL dialects (MySQL, PostgreSQL, etc.)
5. Generate index creation scripts automatically

## 📝 License

This is a sample project for educational and consulting purposes.

## 🤝 Contributing

Feel free to extend and customize for your needs!

## � Deployment

### Streamlit Cloud (Recommended)

1. **Fork this repository** on GitHub
2. **Go to [Streamlit Cloud](https://share.streamlit.io/)**
3. **Connect your GitHub account**
4. **Deploy the app**:
   - Select your forked repository
   - Set main file path: `app.py`
   - Add secrets: `OPENAI_API_KEY=your_key_here`
5. **Your app will be live** at: `https://your-app-name.streamlit.app`

### Local Development

```bash
# Clone repository
git clone https://github.com/yourusername/genai-query-tuner.git
cd genai-query-tuner

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env with your OpenAI API key

# Run locally
streamlit run app.py
```

## �💬 Support

For questions or issues:
1. Check the troubleshooting section
2. Review the sample queries
3. Verify your API key and configuration

---

**Built with ❤️ using Streamlit and OpenAI GPT-4**

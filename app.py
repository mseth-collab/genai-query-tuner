"""
GenAI SQL Query Tuner
Main Streamlit Application
"""
import streamlit as st
from query_optimizer import QueryOptimizer
from sample_queries import SAMPLE_QUERIES
from config import Config
import time

# Page configuration
st.set_page_config(
    page_title=Config.APP_TITLE,
    page_icon=Config.APP_ICON,
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .stTextArea textarea {
        font-family: 'Courier New', monospace;
        font-size: 14px;
    }
    .success-box {
        padding: 20px;
        border-radius: 5px;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        margin: 10px 0;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 5px;
        border-left: 4px solid #007bff;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'optimizer' not in st.session_state:
    try:
        st.session_state.optimizer = QueryOptimizer()
        st.session_state.api_configured = True
    except ValueError as e:
        st.session_state.api_configured = False
        st.session_state.error_message = str(e)

if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None

# Header
st.title(f"{Config.APP_ICON} {Config.APP_TITLE}")
st.markdown("**Analyze and optimize your SQL queries using AI**")
st.markdown("---")

# Check API configuration
if not st.session_state.api_configured:
    st.error("⚠️ OpenAI API Key not configured!")
    st.info("""
    **Setup Instructions:**
    1. Copy `.env.example` to `.env`
    2. Add your OpenAI API key to the `.env` file
    3. Restart the application
    
    ```
    OPENAI_API_KEY=your_actual_api_key_here
    ```
    """)
    st.stop()

# Sidebar
with st.sidebar:
    st.header("📚 Sample Queries")
    st.markdown("Click to load a sample query:")
    
    for name, query in SAMPLE_QUERIES.items():
        if st.button(name, key=f"sample_{name}"):
            st.session_state.current_query = query
    
    st.markdown("---")
    st.header("ℹ️ About")
    st.markdown("""
    This tool uses **GPT-4** to:
    - Identify performance issues
    - Suggest optimizations
    - Rewrite queries efficiently
    - Explain improvements
    
    **Use Cases:**
    - Healthcare systems
    - Financial audits
    - E-commerce platforms
    - Any SQL database
    """)
    
    st.markdown("---")
    st.markdown(f"**Model:** {Config.OPENAI_MODEL}")

# Main content
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📝 Input Query")
    
    # Get query from session state if available
    default_query = st.session_state.get('current_query', '')
    
    query_input = st.text_area(
        "Enter your SQL query:",
        value=default_query,
        height=300,
        placeholder="Paste your SQL query here...",
        key="query_input_area"
    )
    
    analyze_button = st.button("🔍 Analyze & Optimize", type="primary", use_container_width=True)
    
    if analyze_button and query_input.strip():
        with st.spinner("🤖 AI is analyzing your query..."):
            start_time = time.time()
            result = st.session_state.optimizer.analyze_query(query_input)
            end_time = time.time()
            
            result['analysis_time'] = round(end_time - start_time, 2)
            st.session_state.analysis_result = result
            st.rerun()

with col2:
    st.subheader("✨ Optimization Results")
    
    if st.session_state.analysis_result:
        result = st.session_state.analysis_result
        
        if 'error' in result:
            st.error(result['error'])
        else:
            # Show analysis time
            st.success(f"✅ Analysis completed in {result.get('analysis_time', 0)}s")
            
            # Tabs for different sections
            tab1, tab2, tab3, tab4 = st.tabs([
                "🔍 Issues Found",
                "⚡ Optimized Query",
                "💡 Recommendations",
                "📊 Impact"
            ])
            
            with tab1:
                st.markdown("### Issues Identified")
                if result.get('issues'):
                    st.markdown(result['issues'])
                else:
                    st.info("No specific issues found.")
            
            with tab2:
                st.markdown("### Optimized Query")
                if result.get('optimized_query'):
                    st.code(result['optimized_query'], language='sql')
                    
                    # Copy button
                    if st.button("📋 Copy Optimized Query"):
                        st.toast("Query copied to clipboard!")
                else:
                    st.info("No optimization needed.")
            
            with tab3:
                st.markdown("### Recommendations")
                if result.get('recommendations'):
                    st.markdown(result['recommendations'])
                else:
                    st.info("No additional recommendations.")
            
            with tab4:
                st.markdown("### Performance Impact")
                if result.get('performance_impact'):
                    st.markdown(result['performance_impact'])
                else:
                    st.info("No performance impact analysis available.")
            
            # Comparison section
            st.markdown("---")
            st.markdown("### 📊 Before vs After")
            
            comp_col1, comp_col2 = st.columns(2)
            
            with comp_col1:
                st.markdown("**Original Query**")
                st.code(result.get('formatted_original', ''), language='sql')
            
            with comp_col2:
                st.markdown("**Optimized Query**")
                st.code(result.get('optimized_query', ''), language='sql')
    
    else:
        st.info("👈 Enter a SQL query and click 'Analyze & Optimize' to see results")
        
        # Show example
        st.markdown("### Example Output")
        st.markdown("""
        After analysis, you'll see:
        - **Issues Found**: Performance problems identified
        - **Optimized Query**: Improved version of your query
        - **Recommendations**: Best practices to apply
        - **Performance Impact**: Expected improvements
        """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <small>Built with Streamlit and OpenAI GPT-4 | For educational and consulting purposes</small>
</div>
""", unsafe_allow_html=True)

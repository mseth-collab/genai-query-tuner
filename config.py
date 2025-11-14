"""Configuration settings for GenAI Query Tuner"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration"""
    
    # OpenAI Settings
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # Application Settings
    APP_TITLE = "GenAI SQL Query Tuner"
    APP_ICON = "🔧"
    
    # Query Analysis Settings
    MAX_QUERY_LENGTH = 5000
    TEMPERATURE = 0.3  # Lower for more consistent results
    
    @staticmethod
    def validate():
        """Validate required configuration"""
        if not Config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        return True

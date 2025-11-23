"""
Configuration settings for Interview Practice Partner
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration"""
    
    # API Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    
    # Gemini Settings
    GEMINI_MODEL = "gemini-2.0-flash"  # Fast for conversational flow
    GEMINI_FEEDBACK_MODEL = "gemini-2.0-flash"  # More thorough for feedback
    GEMINI_TEMPERATURE = 0.7
    GEMINI_MAX_TOKENS = 2048
    
    # Interview Settings
    MIN_QUESTIONS = 5
    MAX_QUESTIONS = 7
    TARGET_DURATION_MINUTES = 10
    
    # Interview Roles
    INTERVIEW_ROLES = {
        "engineer": "Software Engineer",
        "behavioral": "Behavioral Interview"
    }
    
    # Difficulty Levels
    DIFFICULTY_LEVELS = {
        "easy": "Easy - More guidance and simpler questions",
        "medium": "Medium - Balanced difficulty",
        "hard": "Hard - Complex questions with minimal help"
    }
    
    # Voice Settings
    TTS_LANGUAGE = "en"
    TTS_SLOW = False
    SPEECH_TIMEOUT = 10  # seconds to wait for speech
    PHRASE_TIMEOUT = 5   # seconds of silence to consider finished
    
    # Storage Paths
    DATA_DIR = "data"
    INTERVIEWS_DIR = os.path.join(DATA_DIR, "interviews")
    AUDIO_CACHE_DIR = os.path.join(DATA_DIR, "audio_cache")
    
    # Guardrails
    GUARDRAILS_CONFIG_PATH = "config/guardrails"
    
    # UI Settings
    PAGE_TITLE = "Interview Practice Partner"
    PAGE_ICON = "💼"  # Professional briefcase icon
    LAYOUT = "wide"
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        if not cls.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not found in environment variables. Please check your .env file.")
        
        # Create necessary directories
        os.makedirs(cls.INTERVIEWS_DIR, exist_ok=True)
        os.makedirs(cls.AUDIO_CACHE_DIR, exist_ok=True)

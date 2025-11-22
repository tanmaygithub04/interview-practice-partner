"""
Text-to-speech handler using gTTS
"""
import os
from gtts import gTTS
from src.config import Config
import hashlib


class TTSHandler:
    """Handles text-to-speech conversion"""
    
    def __init__(self):
        """Initialize TTS handler"""
        os.makedirs(Config.AUDIO_CACHE_DIR, exist_ok=True)
        self.cache_dir = Config.AUDIO_CACHE_DIR
    
    def _get_cache_path(self, text: str) -> str:
        """
        Get cache file path for text
        
        Args:
            text: Text to convert
            
        Returns:
            Path to cached audio file
        """
        # Create hash of text for cache filename
        text_hash = hashlib.md5(text.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{text_hash}.mp3")
    
    def text_to_speech(self, text: str, use_cache: bool = True) -> str:
        """
        Convert text to speech and return audio file path
        
        Args:
            text: Text to convert
            use_cache: Whether to use cached audio if available
            
        Returns:
            Path to audio file
        """
        cache_path = self._get_cache_path(text)
        
        # Check cache
        if use_cache and os.path.exists(cache_path):
            return cache_path
        
        # Generate speech
        try:
            tts = gTTS(text=text, lang=Config.TTS_LANGUAGE, slow=Config.TTS_SLOW)
            tts.save(cache_path)
            return cache_path
        except Exception as e:
            print(f"Error generating TTS: {e}")
            return None
    
    def clear_cache(self):
        """Clear all cached audio files"""
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.mp3'):
                    os.remove(os.path.join(self.cache_dir, filename))
        except Exception as e:
            print(f"Error clearing cache: {e}")

"""
Text-to-speech handler using gTTS
"""
import os
from gtts import gTTS
from pydub import AudioSegment
from src.config import Config
import hashlib


class TTSHandler:
    """Handles text-to-speech conversion"""
    
    def __init__(self):
        """Initialize TTS handler"""
        os.makedirs(Config.AUDIO_CACHE_DIR, exist_ok=True)
        self.cache_dir = Config.AUDIO_CACHE_DIR
        self.language = Config.TTS_LANGUAGE
        self.slow = Config.TTS_SLOW
    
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
    
    def text_to_speech(self, text: str, speed: float = 1.0) -> str:
        """
        Convert text to speech and save as audio file with speed adjustment
        
        Args:
            text: Text to convert
            speed: Playback speed multiplier (e.g., 1.25 for 25% faster)
            
        Returns:
            Path to audio file
        """
        if not text:
            return None
        
        # Generate cache key
        cache_key = hashlib.md5(f"{text}_{speed}".encode()).hexdigest()
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.mp3")
        
        # Return cached file if exists
        if os.path.exists(cache_file):
            return cache_file
        
        try:
            # Generate speech with gTTS
            tts = gTTS(text=text, lang=self.language, slow=self.slow)
            
            # Save to temporary file first
            temp_file = os.path.join(self.cache_dir, f"temp_{cache_key}.mp3")
            tts.save(temp_file)
            
            # If speed is not 1.0, modify the audio
            if speed != 1.0:
                
                # Load audio
                audio = AudioSegment.from_mp3(temp_file)
                
                # Change speed (this also changes pitch)
                # For better quality, we should change speed without changing pitch
                # But pydub's simple speed change is: change frame rate
                sound_with_altered_frame_rate = audio._spawn(
                    audio.raw_data,
                    overrides={"frame_rate": int(audio.frame_rate * speed)}
                )
                
                # Convert back to standard frame rate to maintain compatibility
                final_audio = sound_with_altered_frame_rate.set_frame_rate(audio.frame_rate)
                
                # Export to cache file
                final_audio.export(cache_file, format="mp3")
                
                # Clean up temp file
                os.remove(temp_file)
            else:
                # No speed change needed, just rename
                os.rename(temp_file, cache_file)
            
            return cache_file
            
        except Exception as e:
            print(f"Error in TTS: {str(e)}")
            return None
    
    def clear_cache(self):
        """Clear all cached audio files"""
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.mp3'):
                    os.remove(os.path.join(self.cache_dir, filename))
        except Exception as e:
            print(f"Error clearing cache: {e}")

"""
Speech-to-text input handler
"""
# Note: For Streamlit, we'll primarily use the audio_input widget
# This module provides a fallback using speech_recognition if needed

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False
    sr = None


class STTHandler:
    """Handles speech-to-text conversion"""
    
    def __init__(self):
        """Initialize STT handler"""
        self.recognizer = sr.Recognizer() if SPEECH_RECOGNITION_AVAILABLE else None
        self.available = SPEECH_RECOGNITION_AVAILABLE
    
    def is_available(self) -> bool:
        """Check if speech recognition is available"""
        return self.available
    
    def listen_from_microphone(self, timeout: int = 10, phrase_time_limit: int = 30) -> str:
        """
        Listen to microphone and convert to text
        
        Args:
            timeout: Seconds to wait for speech to start
            phrase_time_limit: Maximum seconds for the phrase
            
        Returns:
            Transcribed text or None if failed
        """
        if not self.available:
            return None
        
        try:
            with sr.Microphone() as source:
                print("Listening...")
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                
                # Listen
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                # Recognize using Google Speech Recognition (free)
                text = self.recognizer.recognize_google(audio)
                return text
                
        except sr.WaitTimeoutError:
            print("Listening timed out")
            return None
        except sr.UnknownValueError:
            print("Could not understand audio")
            return None
        except sr.RequestError as e:
            print(f"Could not request results; {e}")
            return None
        except Exception as e:
            print(f"Error in speech recognition: {e}")
            return None
    
    def transcribe_audio_file(self, audio_file_path: str) -> str:
        """
        Transcribe audio from file
        
        Args:
            audio_file_path: Path to audio file
            
        Returns:
            Transcribed text or None if failed
        """
        if not self.available:
            return None
        
        try:
            with sr.AudioFile(audio_file_path) as source:
                audio = self.recognizer.record(source)
                text = self.recognizer.recognize_google(audio)
                return text
        except Exception as e:
            print(f"Error transcribing audio file: {e}")
            return None

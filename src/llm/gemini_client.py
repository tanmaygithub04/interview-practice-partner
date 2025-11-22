"""
Gemini API client for conversational AI
"""
import google.generativeai as genai
from typing import List, Dict, Optional
from src.config import Config


class GeminiClient:
    """Wrapper for Google Gemini API"""
    
    def __init__(self, model_name: str = None):
        """
        Initialize Gemini client
        
        Args:
            model_name: Model to use (defaults to Config.GEMINI_MODEL)
        """
        if not Config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        
        genai.configure(api_key=Config.GEMINI_API_KEY)
        
        self.model_name = model_name or Config.GEMINI_MODEL
        self.model = genai.GenerativeModel(self.model_name)
        self.chat = None
        self.history = []
    
    def start_chat(self, system_instruction: str = None):
        """
        Start a new chat session
        
        Args:
            system_instruction: System-level instruction for the model
        """
        generation_config = {
            "temperature": Config.GEMINI_TEMPERATURE,
            "max_output_tokens": Config.GEMINI_MAX_TOKENS,
        }
        
        if system_instruction:
            model_with_system = genai.GenerativeModel(
                self.model_name,
                system_instruction=system_instruction
            )
            self.chat = model_with_system.start_chat(history=[])
        else:
            self.chat = self.model.start_chat(history=[])
        
        self.history = []
    
    def send_message(self, message: str) -> str:
        """
        Send a message and get response
        
        Args:
            message: User message
            
        Returns:
            Model response as string
        """
        if not self.chat:
            self.start_chat()
        
        response = self.chat.send_message(message)
        
        # Track history
        self.history.append({
            "role": "user",
            "content": message
        })
        self.history.append({
            "role": "assistant",
            "content": response.text
        })
        
        return response.text
    
    def send_message_streaming(self, message: str):
        """
        Send message and get streaming response
        
        Args:
            message: User message
            
        Yields:
            Chunks of the response
        """
        if not self.chat:
            self.start_chat()
        
        response = self.chat.send_message(message, stream=True)
        
        full_response = ""
        for chunk in response:
            if chunk.text:
                full_response += chunk.text
                yield chunk.text
        
        # Track history
        self.history.append({
            "role": "user",
            "content": message
        })
        self.history.append({
            "role": "assistant",
            "content": full_response
        })
    
    def generate_content(self, prompt: str, system_instruction: str = None) -> str:
        """
        Generate content without chat context (one-off generation)
        
        Args:
            prompt: Generation prompt
            system_instruction: Optional system instruction
            
        Returns:
            Generated content
        """
        if system_instruction:
            model = genai.GenerativeModel(
                self.model_name,
                system_instruction=system_instruction
            )
        else:
            model = self.model
        
        response = model.generate_content(prompt)
        return response.text
    
    def reset_chat(self):
        """Reset chat history and start fresh"""
        self.chat = None
        self.history = []
    
    def get_history(self) -> List[Dict[str, str]]:
        """Get conversation history"""
        return self.history
    
    def get_langchain_llm(self):
        """
        Get LangChain-compatible LLM for use with guardrails
        
        Returns:
            LangChain Gemini LLM instance
        """
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        return ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=Config.GEMINI_API_KEY,
            temperature=Config.GEMINI_TEMPERATURE,
        )

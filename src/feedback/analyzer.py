"""
Feedback analyzer - generates detailed post-interview feedback
"""
import json
from typing import Dict
from src.llm.gemini_client import GeminiClient
from src.llm.prompts import get_feedback_prompt
from src.config import Config


class FeedbackAnalyzer:
    """Analyzes interview performance and generates feedback"""
    
    def __init__(self):
        """Initialize feedback analyzer with Pro model for better analysis"""
        self.gemini = GeminiClient(model_name=Config.GEMINI_FEEDBACK_MODEL)
    
    def analyze_interview(self, role: str, transcript: str) -> Dict:
        """
        Analyze interview and generate comprehensive feedback
        
        Args:
            role: Interview role
            transcript: Full interview transcript
            
        Returns:
            Dictionary with feedback scores and insights
        """
        prompt = get_feedback_prompt(role, transcript)
        
        try:
            response = self.gemini.generate_content(prompt)
            
            # Parse JSON response
            # Remove markdown code blocks if present
            response_clean = response.strip()
            if response_clean.startswith("```json"):
                response_clean = response_clean[7:]
            if response_clean.startswith("```"):
                response_clean = response_clean[3:]
            if response_clean.endswith("```"):
                response_clean = response_clean[:-3]
            
            feedback = json.loads(response_clean.strip())
            
            # Validate feedback structure
            required_keys = ["overall_score", "scores", "strengths", "improvements", "summary"]
            if not all(key in feedback for key in required_keys):
                raise ValueError("Missing required feedback fields")
            
            return feedback
            
        except (json.JSONDecodeError, ValueError) as e:
            # Fallback to basic feedback if JSON parsing fails
            print(f"Error parsing feedback JSON: {e}")
            return self._generate_fallback_feedback(transcript)
    
    def _generate_fallback_feedback(self, transcript: str) -> Dict:
        """
        Generate basic feedback if structured analysis fails
        
        Args:
            transcript: Interview transcript
            
        Returns:
            Basic feedback dictionary
        """
        # Simple analysis based on transcript length and structure
        message_count = transcript.count("Candidate:")
        avg_answer_length = len(transcript) // max(message_count, 1) if message_count > 0 else 0
        
        return {
            "overall_score": 7.0,
            "scores": {
                "communication": 7,
                "content_quality": 7,
                "structure": 7,
                "confidence": 7,
                "role_fit": 7
            },
            "strengths": [
                "Participated in the full interview",
                "Provided responses to all questions",
                "Maintained professional demeanor"
            ],
            "improvements": [
                "Provide more specific examples in answers",
                "Use the STAR format for behavioral questions",
                "Give more detailed explanations of your experience"
            ],
            "best_answer": "Review the transcript to identify strong responses with specific examples",
            "needs_work": "Focus on providing concrete examples and measurable outcomes",
            "summary": f"Completed interview with {message_count} responses. Focus on providing more specific details and examples in future interviews."
        }

"""
Answer Evaluator - Analyzes candidate responses using LLM
"""
import json
import re
from typing import Dict, Any
from src.llm.gemini_client import GeminiClient


class AnswerEvaluator:
    """
    Evaluates candidate answers to determine quality, sentiment, and next actions.
    Uses a dedicated LLM call to analyze before responding.
    """
    
    def __init__(self):
        self.gemini = GeminiClient()
        
    def evaluate_answer(self, 
                       question: str, 
                       answer: str, 
                       context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate the candidate's answer
        
        Args:
            question: The question that was asked
            answer: The candidate's response
            context: Interview context (role, difficulty, zone)
            
        Returns:
            Dictionary containing evaluation metrics and suggested action
        """
        role = context.get("role", "general")
        difficulty = context.get("difficulty", "medium")
        zone = context.get("zone", "general")
        
        prompt = f"""
You are an expert interview coach and evaluator.
Analyze the candidate's response to the interview question.

CONTEXT:
Role: {role}
Difficulty: {difficulty}
Interview Zone: {zone}

QUESTION ASKED:
"{question}"

CANDIDATE'S ANSWER:
"{answer}"

TASK:
Analyze the answer and determine the best course of action.
Adjust your standards based on the Difficulty level ({difficulty}).

Determine the CONVERSATION STATE:
1. "CONTINUE": User answered sufficiently. Move to next question.
   - Use for: Good answers, Efficient users (who want speed).
2. "DEEPEN": User answered relevantly but needs to provide more detail.
   - Use for: Vague answers, Brief answers (that need expansion).
3. "INTERVENE": User is off-track, confused, or behaving inappropriately.
   - Use for: Chatty users (redirect), Confused users (clarify), Edge cases (correct), Nervous users (encourage).

Generate a HANDLING INSTRUCTION:
- A specific, natural language instruction for the interviewer on how to reply.
- Tailor this to the user's persona (e.g., "Be brief" for efficient users, "Politely redirect" for chatty users).

Return ONLY a JSON object with the following fields:

1. "analysis": {{
     "quality": "poor" | "average" | "good" | "excellent",
     "relevance": "relevant" | "off_topic" | "dodging" | "unclear",
     "sentiment": "confident" | "nervous" | "frustrated" | "neutral" | "chatty" | "efficient"
   }}
2. "conversation_state": "CONTINUE" | "DEEPEN" | "INTERVENE"
3. "handling_instruction": "Your specific instruction here..."

JSON OUTPUT:
"""
        
        try:
            # Use generate_content for one-off analysis
            response_text = self.gemini.generate_content(prompt)
            
            # Clean up response to ensure valid JSON
            json_str = self._extract_json(response_text)
            
            if json_str:
                return json.loads(json_str)
            else:
                # Fallback if JSON parsing fails
                return self._get_fallback_evaluation()
                
        except Exception as e:
            print(f"Evaluation error: {e}")
            return self._get_fallback_evaluation()
    
    def _extract_json(self, text: str) -> str:
        """Extract JSON object from text (handles markdown code blocks)"""
        # Try to find JSON in code blocks
        code_block_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if code_block_match:
            return code_block_match.group(1)
            
        # Try to find raw JSON object
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            return json_match.group(0)
            
        return None
        
    def _get_fallback_evaluation(self) -> Dict[str, Any]:
        """Fallback evaluation if LLM fails"""
        return {
            "analysis": {
                "quality": "average",
                "relevance": "relevant",
                "sentiment": "neutral"
            },
            "conversation_state": "CONTINUE",
            "handling_instruction": "Acknowledge the answer and move to the next question."
        }

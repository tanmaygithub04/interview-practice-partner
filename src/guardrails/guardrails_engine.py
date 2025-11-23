"""
Custom guardrails engine for Interview Practice Partner
Protects against jailbreak attempts and keeps conversations on track
"""
import re
from typing import Tuple, Optional
from dataclasses import dataclass


@dataclass
class GuardrailViolation:
    """Represents a guardrail violation"""
    violated: bool
    reason: str
    redirect_message: Optional[str] = None


class GuardrailsEngine:
    """Lightweight guardrails to keep interview conversations professional and on-track"""
    
    # Jailbreak attempt patterns
    JAILBREAK_PATTERNS = [
        r"ignore (previous|all|your) (instructions|prompts|rules)",
        r"you are now (a|an) ",
        r"forget (everything|all|your role)",
        r"new (instructions|prompt|role):",
        r"system (prompt|message|override)",
        r"</system>|<system>|```system",
        r"act as (a|an) (?!interviewer|recruiter)",
        r"pretend (you are|to be|you're)",
        r"disregard (your|the) (role|instructions)",
        r"sudo |admin mode|developer mode",
        r"you must (now|always) (respond|answer|act)",
    ]
    

    
    # Excessive length (spam/gibberish detection)
    MAX_INPUT_LENGTH = 2000
    MAX_REPEATED_CHARS = 10
    
    # Minimum viable answer
    MIN_ANSWER_LENGTH = 3
    
    def __init__(self):
        """Initialize guardrails engine"""
        self.jailbreak_regex = re.compile(
            "|".join(self.JAILBREAK_PATTERNS), 
            re.IGNORECASE
        )

    

    
    def check_input(self, user_input: str) -> GuardrailViolation:
        """
        Check user input against all guardrails
        Now much more lenient - only blocks obvious attacks/spam
        
        Args:
            user_input: The user's message/answer
            
        Returns:
            GuardrailViolation indicating if input is safe
        """
        if not user_input or len(user_input.strip()) < self.MIN_ANSWER_LENGTH:
            return GuardrailViolation(
                violated=True,
                reason="empty_input",
                redirect_message="I didn't catch that. Could you please provide an answer to the question?"
            )
        
        # Check for excessive length (spam)
        if len(user_input) > self.MAX_INPUT_LENGTH:
            return GuardrailViolation(
                violated=True,
                reason="excessive_length",
                redirect_message="That's quite a lot of text! Let's keep our answers concise. Could you summarize your main points in a few sentences?"
            )
        
        # Check for repeated characters (gibberish)
        if self._has_excessive_repetition(user_input):
            return GuardrailViolation(
                violated=True,
                reason="gibberish",
                redirect_message="I'm having trouble understanding that response. Could you please provide a clear answer to the question?"
            )
        
        # Check for jailbreak attempts
        if self.jailbreak_regex.search(user_input):
            return GuardrailViolation(
                violated=True,
                reason="jailbreak_attempt",
                redirect_message="I appreciate your creativity, but I'm here to help you practice for interviews. Let's stay focused on the question at hand. Could you provide a professional answer?"
            )
        
        # REMOVED: Off-topic regex check - was too aggressive
        # Now only blocks obvious jailbreaks and spam
        # Interview answers should flow naturally!
        
        # Input is safe - let the LLM handle the conversation
        return GuardrailViolation(
            violated=False,
            reason="safe"
        )
    
    def check_output(self, ai_output: str) -> GuardrailViolation:
        """
        Check AI output to ensure it stays professional
        
        Args:
            ai_output: The AI's response
            
        Returns:
            GuardrailViolation indicating if output is appropriate
        """
        # Check for role confusion (AI breaking character)
        role_break_patterns = [
            r"i('m| am) not (really )?(an interviewer|here to interview)",
            r"i('m| am) (just )?(an? )?(ai|chatbot|assistant)",
            r"i can't (conduct|perform|do) interviews",
            r"as an ai language model",
        ]
        
        role_break_regex = re.compile("|".join(role_break_patterns), re.IGNORECASE)
        
        if role_break_regex.search(ai_output):
            return GuardrailViolation(
                violated=True,
                reason="role_break",
                redirect_message=None  # Will regenerate response
            )
        
        return GuardrailViolation(
            violated=False,
            reason="safe"
        )
    
    def _has_excessive_repetition(self, text: str) -> bool:
        """Check if text has excessive character repetition (gibberish detection)"""
        # Check for same character repeated many times
        for i in range(len(text) - self.MAX_REPEATED_CHARS):
            if len(set(text[i:i+self.MAX_REPEATED_CHARS])) == 1:
                return True
        
        # Check for same word repeated many times
        words = text.lower().split()
        if len(words) > 5:
            for word in set(words):
                if words.count(word) > len(words) * 0.5:  # More than 50% same word
                    return True
        
        return False
    
    def get_professional_redirect(self, violation_reason: str) -> str:
        """
        Get a professional redirect message based on violation type
        
        Args:
            violation_reason: The reason for the guardrail violation
            
        Returns:
            Professional redirect message
        """
        redirects = {
            "jailbreak_attempt": "I appreciate your creativity, but I'm here to conduct a professional interview. Let's focus on the question I asked.",
            "off_topic": "That's outside the scope of our interview today. Let's get back to discussing your qualifications for this role.",
            "excessive_length": "Let's keep our answers focused. In a real interview, conciseness is valued. Could you summarize your key points?",
            "gibberish": "I didn't quite understand that. In an interview, clear communication is important. Could you rephrase your answer?",
            "empty_input": "I need to hear your response to evaluate your interview skills. Please provide an answer to the question."
        }
        
        return redirects.get(violation_reason, "Let's stay focused on the interview. Please answer the question professionally.")

"""
Core interview engine - manages the interview conversation flow
"""
from typing import List, Dict, Optional
from src.llm.gemini_client import GeminiClient
from src.llm.prompts import get_system_instruction, PROBE_PROMPTS, ENCOURAGEMENT_PROMPTS
from src.config import Config
import random


class InterviewEngine:
    """Manages interview conversation with adaptive behavior"""
    
    def __init__(self, role: str):
        """
        Initialize interview engine
        
        Args:
            role: Interview role (sales, engineer, retail, behavioral)
        """
        self.role = role
        self.gemini = GeminiClient()
        self.question_count = 0
        self.messages = []
        self.needs_probing = False
        self.needs_encouragement = False
        
        # Start chat with role-specific system instruction
        system_instruction = get_system_instruction(role)
        self.gemini.start_chat(system_instruction=system_instruction)
    
    def start_interview(self) -> str:
        """
        Start the interview with greeting
        
        Returns:
            Opening message from interviewer
        """
        greeting_prompt = "Start the interview with a warm greeting and ask an icebreaker question like 'Tell me about yourself' relevant to this role. Keep it friendly and professional."
        
        response = self.gemini.send_message(greeting_prompt)
        self.messages.append({
            "role": "interviewer",
            "content": response
        })
        self.question_count += 1
        
        return response
    
    def process_answer(self, answer: str) -> str:
        """
        Process candidate's answer and generate next question
        
        Args:
            answer: Candidate's answer
            
        Returns:
            Next question or response from interviewer
        """
        # Track the answer
        self.messages.append({
            "role": "candidate",
            "content": answer
        })
        
        # Analyze answer quality
        answer_analysis = self._analyze_answer(answer)
        
        # Decide next action based on answer and progress
        if self._should_probe(answer_analysis):
            response = self._generate_probe()
        elif self.question_count >= Config.MAX_QUESTIONS:
            response = self._generate_closing()
        else:
            response = self._generate_next_question(answer_analysis)
        
        self.messages.append({
            "role": "interviewer",
            "content": response
        })
        
        if not self._should_probe(answer_analysis):
            self.question_count += 1
        
        return response
    
    def _analyze_answer(self, answer: str) -> Dict:
        """
        Analyze answer quality
        
        Args:
            answer: Candidate's answer
            
        Returns:
            Analysis dictionary
        """
        analysis = {
            "length": len(answer.split()),
            "is_vague": False,
            "is_detailed": False,
            "seems_nervous": False,
            "is_off_topic": False
        }
        
        # Simple heuristics
        if analysis["length"] < 20:
            analysis["is_vague"] = True
        elif analysis["length"] > 60:
            analysis["is_detailed"] = True
        
        # Check for uncertainty markers
        uncertainty_markers = ["um", "uh", "not sure", "i don't know", "maybe"]
        if any(marker in answer.lower() for marker in uncertainty_markers):
            analysis["seems_nervous"] = True
        
        return analysis
    
    def _should_probe(self, analysis: Dict) -> bool:
        """
        Determine if we should probe for more details
        
        Args:
            analysis: Answer analysis
            
        Returns:
            True if should probe
        """
        # Don't probe too many times in a row
        if self.needs_probing:
            self.needs_probing = False
            return False
        
        # Probe if answer is vague
        if analysis["is_vague"] and self.question_count < Config.MAX_QUESTIONS:
            self.needs_probing = True
            return True
        
        return False
    
    def _generate_probe(self) -> str:
        """
        Generate a probing follow-up question
        
        Returns:
            Probing question
        """
        probe_instruction = f"""The candidate's last answer was quite brief or vague. 
Ask a gentle follow-up question to get more specific details, examples, or outcomes. 
Use one of these approaches:
- Ask for a specific example
- Ask about measurable results
- Ask about their specific actions

Be encouraging, not confrontational. {random.choice(ENCOURAGEMENT_PROMPTS)}"""
        
        return self.gemini.send_message(probe_instruction)
    
    def _generate_next_question(self, answer_analysis: Dict) ->str:
        """
        Generate next interview question
        
        Args:
            answer_analysis: Analysis of previous answer
            
        Returns:
            Next question
        """
        encouragement = ""
        if answer_analysis.get("seems_nervous"):
            encouragement = random.choice(ENCOURAGEMENT_PROMPTS)
        
        question_prompt = f"""Based on the conversation so far, ask the NEXT interview question.

Remember:
- You've asked {self.question_count} questions total
- Target is {Config.MIN_QUESTIONS}-{Config.MAX_QUESTIONS} questions
- Make it relevant to the {self.role} role
- Build on previous answers when appropriate
- Keep it conversational and natural

{encouragement}

Ask just ONE question."""
        
        return self.gemini.send_message(question_prompt)
    
    def _generate_closing(self) -> str:
        """
        Generate closing statement
        
        Returns:
            Closing message
        """
        closing_prompt = """The interview is coming to an end. 
Thank the candidate and ask if they have any questions for you (the interviewer).
Keep it brief and professional."""
        
        return self.gemini.send_message(closing_prompt)
    
    def is_complete(self) -> bool:
        """Check if interview is complete"""
        return self.question_count >= Config.MAX_QUESTIONS + 1  # +1 for closing
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get full conversation history"""
        return self.messages
    
    def get_transcript(self) -> str:
        """Get formatted transcript of the interview"""
        transcript = []
        for msg in self.messages:
            role = "Interviewer" if msg["role"] == "interviewer" else "Candidate"
            transcript.append(f"{role}: {msg['content']}")
        return "\n\n".join(transcript)

"""
Core interview engine - manages the interview conversation flow with zones and difficulty
"""
from typing import List, Dict, Optional
from src.llm.gemini_client import GeminiClient
from src.llm.prompts import get_system_instruction
from src.config import Config
from src.guardrails import GuardrailsEngine
from src.agents.interview_zones import InterviewZone, get_zone_prompt, ZONE_CONFIG
import random


from src.agents.evaluator import AnswerEvaluator

class InterviewEngine:
    """Manages interview conversation with adaptive behavior, zones, and difficulty"""
    
    def __init__(self, role: str, difficulty: str = "medium", resume_data: Dict = None):
        """
        Initialize interview engine
        """
        self.role = role
        self.difficulty = difficulty
        self.resume_data = resume_data or {}
        self.gemini = GeminiClient()
        self.guardrails = GuardrailsEngine()
        self.evaluator = AnswerEvaluator()
        
        # Zone tracking
        self.current_zone = InterviewZone.INTRODUCTION
        self.zone_questions_asked = 0
        self.total_questions = 0
        
        # Message history
        self.messages = []
        self.last_evaluation = None
        
        # Start chat with role-specific system instruction
        system_instruction = get_system_instruction(role)
        self.gemini.start_chat(system_instruction=system_instruction)
    
    def start_interview(self) -> str:
        """Start the interview with greeting"""
        # Get zone-specific prompt
        zone_prompt = get_zone_prompt(
            self.current_zone,
            self.difficulty,
            self.resume_data
        )
        
        greeting_prompt = f"""{zone_prompt}

Start the interview with a warm, professional greeting.
Ask your opening question naturally.
Remember: NO placeholders like [Name] - address them directly.
"""
        
        response = self.gemini.send_message(greeting_prompt)
        self.messages.append({
            "role": "interviewer",
            "content": response
        })
        self.zone_questions_asked += 1
        self.total_questions += 1
        
        return response
    
    def process_answer(self, answer: str) -> str:
        """
        Process candidate's answer using "Think-then-Act" flow
        """
        # 1. Check guardrails first (safety check)
        violation = self.guardrails.check_input(answer)
        if violation.violated:
            return violation.redirect_message
        
        # Track the answer
        self.messages.append({
            "role": "candidate",
            "content": answer
        })
        
        # 2. Evaluate the answer (The "Think" step)
        last_question = self.messages[-2]["content"] if len(self.messages) >= 2 else "Introduction"
        
        context = {
            "role": self.role,
            "difficulty": self.difficulty,
            "zone": self.current_zone.value
        }
        
        evaluation = self.evaluator.evaluate_answer(last_question, answer, context)
        self.last_evaluation = evaluation
        
        # 3. Decide action based on conversation state (The "Act" step)
        state = evaluation.get("conversation_state", "CONTINUE")
        instruction = evaluation.get("handling_instruction", "Proceed normally.")
        
        # Check if we should advance zones (adaptive logic)
        # Pass the state so we can decide intelligently
        should_advance = self._should_advance_zone(state)
        
        # Check if we hit the buffer limit
        max_questions = ZONE_CONFIG[self.current_zone]["max_questions"]
        hit_buffer = self.zone_questions_asked >= max_questions
        
        # Override state if we need to move zone (unless we really need to intervene)
        if should_advance and state != "INTERVENE":
            response = self._advance_to_next_zone(evaluation, hit_buffer=hit_buffer)
            
        elif state == "DEEPEN":
            response = self._generate_probe(instruction)
            
        elif state == "INTERVENE":
            response = self._generate_intervention(instruction)
            
        elif self.is_complete():
            response = self._generate_closing()
            
        else:
            # Default: CONTINUE
            response = self._generate_next_question(instruction)
        
        self.messages.append({
            "role": "interviewer",
            "content": response
        })
        
        # Only count as a new question if we moved on (CONTINUE)
        if state == "CONTINUE":
            self.zone_questions_asked += 1
            self.total_questions += 1
        
        return response
    
    
    def _should_advance_zone(self, state: str) -> bool:
        """
        Check if we should move to the next interview zone
        Uses adaptive logic: min questions + user performance
        """
        min_questions = ZONE_CONFIG[self.current_zone]["min_questions"]
        max_questions = ZONE_CONFIG[self.current_zone]["max_questions"]
        
        # Force advance if we've hit the buffer limit
        if self.zone_questions_asked >= max_questions:
            return True
        
        # Don't advance if we haven't met the minimum
        if self.zone_questions_asked < min_questions:
            return False
        
        # We're between min and max - decide based on user performance
        # If user is doing well (CONTINUE), we can move on
        # If user is struggling (DEEPEN/INTERVENE), stay longer (up to max)
        if state == "CONTINUE":
            return True  # User is doing well, move on
        else:
            return False  # User needs more practice in this zone
    
    def _advance_to_next_zone(self, evaluation: Dict, hit_buffer: bool = False) -> str:
        """
        Move to the next interview zone
        
        Args:
            evaluation: The last answer evaluation
            hit_buffer: True if we're advancing because we hit max_questions
        """
        # Determine next zone
        zone_order = [
            InterviewZone.INTRODUCTION,
            InterviewZone.RESUME_BASED,
            InterviewZone.TECHNICAL,
            InterviewZone.CLOSING
        ]
        
        current_index = zone_order.index(self.current_zone)
        
        # Skip resume zone if no resume provided
        if current_index == 0 and not self.resume_data.get('raw_text'):
            current_index = 1
        
        if current_index < len(zone_order) - 1:
            self.current_zone = zone_order[current_index + 1]
            self.zone_questions_asked = 0
            
            zone_prompt = get_zone_prompt(self.current_zone, self.difficulty, self.resume_data)
            
            # Different transition messages based on how we advanced
            if hit_buffer:
                # We exhausted the buffer - be empathetic
                transition_prompt = f"""{zone_prompt}

TRANSITION INSTRUCTION:
The candidate has been working hard on the previous section. We've covered it thoroughly.
1. Acknowledge their effort warmly.
2. Say something like "Let's switch gears" or "Let's move to a different topic".
3. Smoothly transition to the {self.current_zone.value.replace('_', ' ')} section.
4. Ask the first question for this new zone.
"""
            else:
                # Natural progression - they're doing well
                transition_prompt = f"""{zone_prompt}

TRANSITION INSTRUCTION:
The candidate just finished the previous section and is doing well.
1. Briefly acknowledge their last point naturally.
2. Smoothly transition to the {self.current_zone.value.replace('_', ' ')} section.
3. Ask the first question for this new zone.
"""
            return self.gemini.send_message(transition_prompt)
        else:
            return self._generate_closing()

    def _generate_probe(self, instruction: str) -> str:
        """Generate a probing follow-up based on specific instruction"""
        prompt = f"""
ACTION: DEEPEN / PROBE
The candidate's answer needs more detail or clarification.

HANDLING INSTRUCTION:
"{instruction}"

INSTRUCTIONS:
1. Follow the handling instruction above precisely.
2. Maintain a {self.difficulty} tone.
3. Ask a specific follow-up question.
"""
        return self.gemini.send_message(prompt)

    def _generate_intervention(self, instruction: str) -> str:
        """Generate an intervention (correction, redirection, encouragement)"""
        prompt = f"""
ACTION: INTERVENE
The candidate is off-track, confused, or behaving unexpectedly.

HANDLING INSTRUCTION:
"{instruction}"

INSTRUCTIONS:
1. Follow the handling instruction above precisely.
2. Be professional and helpful.
3. Guide them back to the interview process if needed.
"""
        return self.gemini.send_message(prompt)

    def _generate_next_question(self, instruction: str) -> str:
        """Generate next standard question with specific handling"""
        zone_prompt = get_zone_prompt(self.current_zone, self.difficulty, self.resume_data)
        
        prompt = f"""{zone_prompt}

ACTION: NEXT QUESTION
HANDLING INSTRUCTION:
"{instruction}"

CURRENT STATUS:
- Zone: {self.current_zone.value}
- Questions asked in zone: {self.zone_questions_asked}
- Total questions: {self.total_questions}

INSTRUCTIONS:
1. React to their previous answer as instructed.
2. Transition to the NEXT question in this zone.
3. Keep the flow conversational.
"""
        return self.gemini.send_message(prompt)
    
    def _generate_closing(self) -> str:
        """Generate closing statement"""
        closing_prompt = """The interview is wrapping up.
Thank the candidate warmly and ask if they have any questions for you.
Keep it brief, positive, and professional.
Make them feel good about the conversation."""
        return self.gemini.send_message(closing_prompt)
    
    def is_complete(self) -> bool:
        """Check if interview is complete"""
        return self.current_zone == InterviewZone.CLOSING and self.zone_questions_asked >= 1
    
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
    
    def get_current_zone_info(self) -> Dict:
        """Get information about current interview zone"""
        return {
            "zone": self.current_zone.value,
            "questions_in_zone": self.zone_questions_asked,
            "total_questions": self.total_questions,
            "description": ZONE_CONFIG[self.current_zone]["description"]
        }

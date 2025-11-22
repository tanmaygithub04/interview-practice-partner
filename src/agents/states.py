"""
State definitions for the interview workflow
"""
from typing import TypedDict, List, Dict, Optional, Annotated
import operator


class InterviewState(TypedDict):
    """
    Central state for the interview LangGraph workflow
    
    This state is passed between all nodes in the graph and tracks
    the complete interview session.
    """
    # Configuration
    role: str  # "sales", "engineer", "retail", "behavioral"
    input_mode: str  # "voice", "text"
    
    # Conversation tracking
    messages: Annotated[List[Dict[str, str]], operator.add]  # Full conversation history
    question_count: int  # Number of questions asked so far
    
    # Context & intelligence
    user_profile: Dict[str, any]  # Inferred characteristics (experience level, nervousness, etc.)
    topics_covered: List[str]  # Topics already discussed
    last_answer_quality: Optional[str]  # "good", "vague", "off_topic", etc.
    needs_probing: bool  # Flag for follow-up questions
    needs_encouragement: bool  # Flag if user seems nervous
    
    # Flow control
    current_state: str  # Current node name for debugging
    is_complete: bool  # Interview finished
    timestamp_start: str  # Start time
    session_id: str  # Unique session identifier
    
    # Answer quality tracking (for adaptive difficulty)
    answer_quality_scores: List[int]  # Scores 1-5 for each answer
    
    # Pending input (for voice/text input handling)
    pending_user_input: Optional[str]


def create_initial_state(role: str, input_mode: str, session_id: str, timestamp: str) -> InterviewState:
    """
    Create initial state for a new interview session
    
    Args:
        role: Interview role
        input_mode: Voice or text
        session_id: Unique session identifier
        timestamp: Start timestamp
        
    Returns:
        Initial InterviewState
    """
    return InterviewState(
        role=role,
        input_mode=input_mode,
        messages=[],
        question_count=0,
        user_profile={
            "experience_level": "unknown",
            "nervousness": "unknown",
            "communication_style": "unknown"
        },
        topics_covered=[],
        last_answer_quality=None,
        needs_probing=False,
        needs_encouragement=False,
        current_state="initializing",
        is_complete=False,
        timestamp_start=timestamp,
        session_id=session_id,
        answer_quality_scores=[],
        pending_user_input=None
    )

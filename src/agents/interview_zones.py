"""
Interview zones and difficulty settings
"""
from enum import Enum
from typing import Dict


class InterviewZone(Enum):
    """Different phases of the interview"""
    INTRODUCTION = "introduction"
    RESUME_BASED = "resume_based"
    TECHNICAL = "technical"
    CLOSING = "closing"


class Difficulty(Enum):
    """Interview difficulty levels"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


# Difficulty configurations
DIFFICULTY_CONFIG = {
    "easy": {
        "help_level": "high",
        "question_complexity": "basic",
        "provide_hints": True,
        "encouragement_frequency": "high",
        "follow_up_depth": "shallow",
        "description": "More guidance and simpler questions"
    },
    "medium": {
        "help_level": "moderate",
        "question_complexity": "intermediate",
        "provide_hints": True,
        "encouragement_frequency": "moderate",
        "follow_up_depth": "moderate",
        "description": "Balanced difficulty"
    },
    "hard": {
        "help_level": "minimal",
        "question_complexity": "advanced",
        "provide_hints": False,
        "encouragement_frequency": "low",
        "follow_up_depth": "deep",
        "description": "Complex questions with minimal help"
    }
}


# Zone configurations with adaptive progression
# min_questions: Minimum questions before considering zone transition
# max_questions: Maximum buffer - force transition if reached
ZONE_CONFIG = {
    InterviewZone.INTRODUCTION: {
        "min_questions": 1,
        "max_questions": 2,  # Extra question if nervous/struggling
        "description": "Introductory questions to get started",
        "example": "Tell me about yourself"
    },
    InterviewZone.RESUME_BASED: {
        "min_questions": 2,
        "max_questions": 4,  # Buffer for follow-ups
        "description": "Questions based on your resume",
        "example": "Tell me about your experience with..."
    },
    InterviewZone.TECHNICAL: {
        "min_questions": 3,
        "max_questions": 5,  # Buffer for deeper technical probing
        "description": "Role-specific technical/behavioral questions",
        "example": "How would you approach..."
    },
    InterviewZone.CLOSING: {
        "min_questions": 1,
        "max_questions": 1,  # Closing is always just one
        "description": "Closing and candidate questions",
        "example": "Do you have any questions for me?"
    }
}


def get_difficulty_prompt_modifier(difficulty: str) -> str:
    """Get prompt modification based on difficulty level"""
    
    modifiers = {
        "easy": """
DIFFICULTY: EASY
- Ask straightforward, foundational questions
- Provide gentle hints if the candidate seems stuck
- Offer encouragement frequently
- Break down complex topics into simpler parts
- Be supportive and patient
""",
        "medium": """
DIFFICULTY: MEDIUM
- Ask standard interview questions
- Provide occasional hints when needed
- Balance challenge with support
- Follow up on interesting points moderately
- Maintain professional yet encouraging tone
""",
        "hard": """
DIFFICULTY: HARD
- Ask challenging, multi-layered questions
- Minimal hints - let candidate work through problems
- Probe deeply into technical details and trade-offs
- Ask follow-up questions that test understanding
- Maintain professional, evaluative tone
- Challenge assumptions and ask for justifications
"""
    }
    
    return modifiers.get(difficulty, modifiers["medium"])


def get_zone_prompt(zone: InterviewZone, difficulty: str, resume_data: Dict = None) -> str:
    """Generate zone-specific prompt instructions"""
    
    base_prompt = f"You are currently in the {zone.value.upper().replace('_', ' ')} phase of the interview.\n"
    
    if zone == InterviewZone.INTRODUCTION:
        base_prompt += """
Ask an opening question to help the candidate introduce themselves.
Good examples:
- "Tell me a bit about yourself and what interests you in this role."
- "Walk me through your background and what led you here today."

Keep it friendly and welcoming. This is the icebreaker.
"""
    
    elif zone == InterviewZone.RESUME_BASED:
        if resume_data and resume_data.get('raw_text'):
            base_prompt += f"""
Ask questions specifically about their resume/experience.

Resume Context:
{resume_data.get('raw_text', '')[:500]}...

Skills mentioned: {', '.join(resume_data.get('skills', [])[:5])}
Projects: {len(resume_data.get('projects', []))} listed

Ask about:
- Specific projects or experiences mentioned
- Technical choices they made
- Challenges they faced
- Results and outcomes

Make questions specific to their actual experience, not generic.
"""
        else:
            base_prompt += """
Since no resume was provided, ask about their general experience and background.
Ask about:
- Previous roles and responsibilities
- Projects they're proud of
- Technical challenges they've solved
"""
    
    elif zone == InterviewZone.TECHNICAL:
        base_prompt += """
Ask role-specific questions that test technical knowledge or behavioral competencies.

For Software Engineer roles, consider:
- System design questions
- Algorithm and data structure concepts
- Coding scenarios and problem-solving
- Architecture and scalability
- Best practices and trade-offs

For Behavioral roles, use STAR format:
- Situation, Task, Action, Result
- Leadership and teamwork
 - Conflict resolution
- Handling failure
- Making decisions under pressure
"""
    
    elif zone == InterviewZone.CLOSING:
        base_prompt += """
Wrap up the interview professionally.
- Thank them for their time
- Ask if they have any questions for you (the interviewer)
- Give them a chance to add anything they'd like to highlight

Keep it brief and positive.
"""
    
    # Add difficulty modifier
    base_prompt += "\n" + get_difficulty_prompt_modifier(difficulty)
    
    return base_prompt

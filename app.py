"""
Interview Practice Partner - Main Streamlit Application
"""
import streamlit as st
from datetime import datetime
import time
import os

# Import our modules
from src.config import Config
from src.agents.interview_engine import InterviewEngine
from src.feedback.analyzer import FeedbackAnalyzer
from src.storage.manager import StorageManager
from src.voice.output_handler import TTSHandler

# Page configuration
st.set_page_config(
    page_title=Config.PAGE_TITLE,
    page_icon=Config.PAGE_ICON,
    layout=Config.LAYOUT,
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    st.session_state.interview_active = False
    st.session_state.interview_engine = None
    st.session_state.messages = []
    st.session_state.session_id = None
    st.session_state.role = None
    st.session_state.input_mode = "text"
    st.session_state.start_time = None
    st.session_state.tts_enabled = True
    st.session_state.show_feedback = False
    st.session_state.feedback_data = None

# Initialize managers
storage = StorageManager()
tts_handler = TTSHandler()

def validate_api_key():
    """Validate that API key is configured"""
    try:
        Config.validate()
        return True
    except ValueError as e:
        st.error(f"❌ Configuration Error: {str(e)}")
        st.info("Please add your Gemini API key to a `.env` file in the project root:")
        st.code("GEMINI_API_KEY=your_api_key_here")
        return False

def start_new_interview(role: str, input_mode: str):
    """Start a new interview session"""
    st.session_state.role = role
    st.session_state.input_mode = input_mode
    st.session_state.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.session_state.start_time = datetime.now()
    st.session_state.messages = []
    st.session_state.show_feedback = False
    st.session_state.feedback_data = None
    
    # Initialize interview engine
    st.session_state.interview_engine = InterviewEngine(role)
    
    # Get opening question
    opening = st.session_state.interview_engine.start_interview()
    st.session_state.messages.append({
        "role": "interviewer",
        "content": opening
    })
    
    st.session_state.interview_active = True

def end_interview():
    """End interview and generate feedback"""
    if st.session_state.interview_engine:
        # Generate feedback
        with st.spinner("Analyzing your interview performance..."):
            analyzer = FeedbackAnalyzer()
            transcript = st.session_state.interview_engine.get_transcript()
            feedback = analyzer.analyze_interview(st.session_state.role, transcript)
            
            st.session_state.feedback_data = feedback
            st.session_state.show_feedback = True
            
            # Save session
            duration = (datetime.now() - st.session_state.start_time).total_seconds()
            session_data = {
                "session_id": st.session_state.session_id,
                "role": st.session_state.role,
                "input_mode": st.session_state.input_mode,
                "timestamp_start": st.session_state.start_time.isoformat(),
                "duration_seconds": int(duration),
                "messages": st.session_state.messages,
                "feedback": feedback
            }
            
            storage.save_interview(session_data)
            
        st.session_state.interview_active = False

def display_feedback(feedback: dict):
    """Display feedback in a nice format"""
    st.header("📊 Interview Feedback")
    
    # Overall score
    overall = feedback.get("overall_score", 0)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.metric("Overall Score", f"{overall}/10", delta=None)
    
    st.divider()
    
    # Individual scores
    st.subheader("Detailed Scores")
    scores = feedback.get("scores", {})
    
    col1, col2 = st.columns(2)
    with col1:
        for key in ["communication", "content_quality", "structure"]:
            score = scores.get(key, 0)
            st.progress(score / 10, text=f"{key.replace('_', ' ').title()}: {score}/10")
    
    with col2:
        for key in ["confidence", "role_fit"]:
            score = scores.get(key, 0)
            st.progress(score / 10, text=f"{key.replace('_', ' ').title()}: {score}/10")
    
    st.divider()
    
    # Strengths and improvements
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("💪 Strengths")
        strengthsfor strength in feedback.get("strengths", []):
            st.success(f"✓ {strength}")
    
    with col2:
        st.subheader("📈 Areas for Improvement")
        for improvement in feedback.get("improvements", []):
            st.info(f"→ {improvement}")
    
    st.divider()
    
    # Best and worst answers
    st.subheader("🎯 Answer Analysis")
    
    with st.expander("Best Answer", expanded=True):
        st.write(feedback.get("best_answer", "N/A"))
    
    with st.expander("Needs More Work"):
        st.write(feedback.get("needs_work", "N/A"))
    
    st.divider()
    
    # Summary
    st.subheader("📝 Summary")
    st.write(feedback.get("summary", "No summary available"))

# Main App
def main():
    """Main application logic"""
    
    # Sidebar
    with st.sidebar:
        st.title(Config.PAGE_ICON + " Interview Coach")
        st.markdown("Practice interviews with AI")
        
        st.divider()
        
        # Statistics
        stats = storage.get_stats()
        st.metric("Total Interviews", stats.get("total_interviews", 0))
        st.metric("Average Score", f"{stats.get('average_score', 0)}/10")
        
        st.divider()
        
        # Settings
        st.subheader("⚙️ Settings")
        st.session_state.tts_enabled = st.checkbox("Enable Voice Output (TTS)", value=st.session_state.tts_enabled)
        
        if st.button("🗑️ Clear Audio Cache"):
            tts_handler.clear_cache()
            st.success("Cache cleared!")
    
    # Main content
    if not validate_api_key():
        return
    
    # Welcome Screen
    if not st.session_state.interview_active and not st.session_state.show_feedback:
        st.title(Config.PAGE_TITLE)
        st.markdown("### Your AI-Powered Interview Practice Partner")
        st.markdown("Practice for job interviews with realistic AI-driven conversations and get detailed feedback.")
        
        st.divider()
        
        # Role selection
        st.subheader("🎯 Choose Interview Type")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💼 Sales Interview", use_container_width=True, type="primary"):
                start_new_interview("sales", "text")
                st.rerun()
            
            if st.button("💻 Software Engineer", use_container_width=True, type="primary"):
                start_new_interview("engineer", "text")
                st.rerun()
        
        with col2:
            if st.button("🛍️ Retail Associate", use_container_width=True, type="primary"):
                start_new_interview("retail", "text")
                st.rerun()
            
            if st.button("📋 Behavioral Interview", use_container_width=True, type="primary"):
                start_new_interview("behavioral", "text")
                st.rerun()
        
        st.divider()
        
        # Previous interviews
        st.subheader("📚 Interview History")
        
        interviews = storage.list_interviews(limit=10)
        if interviews:
            for interview in interviews:
                with st.expander(f"{interview['role'].title()} - {interview['timestamp'][:10]} (Score: {interview.get('overall_score', 'N/A')}/10)"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Questions", interview.get('question_count', 0))
                    with col2:
                        st.metric("Duration", f"{interview.get('duration_seconds', 0)//60} min")
                    with col3:
                        if st.button("View", key=f"view_{interview['session_id']}"):
                            # Load and display this interview
                            session_data = storage.load_interview(interview['session_id'])
                            if session_data:
                                st.session_state.messages = session_data.get('messages', [])
                                st.session_state.feedback_data = session_data.get('feedback')
                                st.session_state.show_feedback = True
                                st.session_state.role = session_data.get('role')
                                st.rerun()
        else:
            st.info("No previous interviews. Start your first one above!")
    
    # Active Interview
    elif st.session_state.interview_active:
        # Header
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.title(f"🎤 {Config.INTERVIEW_ROLES[st.session_state.role]}")
        with col2:
            questions_asked = st.session_state.interview_engine.question_count
            st.metric("Question", f"{questions_asked}/{Config.MAX_QUESTIONS}")
        with col3:
            duration = (datetime.now() - st.session_state.start_time).total_seconds()
            st.metric("Time", f"{int(duration//60)}:{int(duration%60):02d}")
        
        st.divider()
        
        # Display conversation
        for message in st.session_state.messages:
            role = message["role"]
            content = message["content"]
            
            if role == "interviewer":
                with st.chat_message("assistant", avatar="👔"):
                    st.write(content)
                    
                    # Play audio if TTS enabled
                    if st.session_state.tts_enabled:
                        audio_path = tts_handler.text_to_speech(content)
                        if audio_path and os.path.exists(audio_path):
                            with open(audio_path, 'rb') as audio_file:
                                audio_bytes = audio_file.read()
                                st.audio(audio_bytes, format='audio/mp3', autoplay=True)
            else:
                with st.chat_message("user", avatar="🙋"):
                    st.write(content)
        
        # Input area
        if not st.session_state.interview_engine.is_complete():
            user_input = st.chat_input("Type your answer here...")
            
            if user_input:
                # Add user message
                st.session_state.messages.append({
                    "role": "candidate",
                    "content": user_input
                })
                
                # Get next question
                response = st.session_state.interview_engine.process_answer(user_input)
                
                st.session_state.messages.append({
                    "role": "interviewer",
                    "content": response
                })
                
                st.rerun()
            
            # End interview button
            if st.button("✅ End Interview & Get Feedback", type="secondary"):
                end_interview()
                st.rerun()
        else:
            st.success("Interview complete! Click below to see your feedback.")
            if st.button("📊 Get Feedback", type="primary"):
                end_interview()
                st.rerun()
    
    # Show Feedback
    elif st.session_state.show_feedback and st.session_state.feedback_data:
        st.title(f"📊 Feedback: {Config.INTERVIEW_ROLES.get(st.session_state.role, 'Interview')}")
        display_feedback(st.session_state.feedback_data)
        
        st.divider()
        
        # Show transcript
        with st.expander("📝 View Full Transcript"):
            for msg in st.session_state.messages:
                role_label = "**Interviewer:**" if msg["role"] == "interviewer" else "**You:**"
                st.markdown(f"{role_label} {msg['content']}\n")
        
        # Action buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Start New Interview", type="primary", use_container_width=True):
                st.session_state.show_feedback = False
                st.session_state.feedback_data = None
                st.session_state.messages = []
                st.rerun()
        with col2:
            if st.button("🏠 Back to Home", use_container_width=True):
                st.session_state.show_feedback = False
                st.session_state.feedback_data = None
                st.session_state.messages = []
                st.rerun()

if __name__ == "__main__":
    main()

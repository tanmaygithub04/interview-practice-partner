"""
Interview Practice Partner - Main Streamlit Application (Redesigned)
"""
import streamlit as st
from datetime import datetime
import time
import os
import base64

# Import our modules
from src.config import Config
from src.agents.interview_engine import InterviewEngine
from src.feedback.analyzer import FeedbackAnalyzer
from src.storage.manager import StorageManager
from src.voice.output_handler import TTSHandler
from src.resume.resume_parser import ResumeParser

# Page configuration
st.set_page_config(
    page_title=Config.PAGE_TITLE,
    page_icon=Config.PAGE_ICON,
    layout=Config.LAYOUT,
    initial_sidebar_state="collapsed"
)

# Custom CSS for better UI
st.markdown("""
<style>
    /* Hide audio player controls */
    audio {
        display: none;
    }
    
    /* Better chat styling */
    .stChatMessage {
        padding: 1rem;
        border-radius: 0.5rem;
    }
    
    /* State indicator */
    .state-indicator {
        padding: 0.75rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        text-align: center;
        font-weight: 500;
    }
    
    .your-turn {
        background-color: #e8f5e9;
        color: #2e7d32;
        border: 2px solid #4caf50;
    }
    
    .interviewer-thinking {
        background-color: #fff3e0;
        color: #e65100;
        border: 2px solid #ff9800;
    }
    
    /* Zone indicator */
    .zone-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 500;
        margin-right: 0.5rem;
    }
    
    /* Settings button */
    .settings-btn {
        position: fixed;
        top: 1rem;
        right: 1rem;
        z-index: 1000;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    st.session_state.page = "home"  # home, setup, interview, feedback
    st.session_state.interview_active = False
    st.session_state.interview_engine = None
    st.session_state.messages = []
    st.session_state.session_id = None
    st.session_state.role = None
    st.session_state.difficulty = "medium"
    st.session_state.resume_data = None
    st.session_state.start_time = None
    st.session_state.tts_enabled = True
    st.session_state.playback_speed = 1.25
    st.session_state.show_feedback = False
    st.session_state.feedback_data = None
    st.session_state.show_settings = False
    st.session_state.word_limit_reminder = True

# Initialize managers
storage = StorageManager()
tts_handler = TTSHandler()
resume_parser = ResumeParser()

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

def play_audio(text: str, message_index: int, force: bool = False):
    """Play TTS audio at specified speed with unique key"""
    if st.session_state.tts_enabled and text:
        # Generate unique key for this audio
        audio_key = f"audio_{st.session_state.session_id}_{message_index}"
        
        # Only play if not already played OR forced
        if force or audio_key not in st.session_state.get('played_audio', set()):
            try:
                # Generate audio with speed modification
                audio_path = tts_handler.text_to_speech(text, speed=st.session_state.playback_speed)
                
                if audio_path and os.path.exists(audio_path):
                    with open(audio_path, 'rb') as audio_file:
                        audio_bytes = audio_file.read()
                        # Just use st.audio since speed is already in the file
                        st.audio(audio_bytes, format='audio/mp3', autoplay=True)
                    
                    # Mark as played
                    if 'played_audio' not in st.session_state:
                        st.session_state.played_audio = set()
                    st.session_state.played_audio.add(audio_key)
            except Exception as e:
                # Audio failed - just skip it, don't crash
                st.caption(f"🔇 Audio unavailable (network issue)")
                print(f"TTS error: {e}")

def start_new_interview(role: str, difficulty: str, resume_data: dict = None):
    """Start a new interview session"""
    st.session_state.role = role
    st.session_state.difficulty = difficulty
    st.session_state.resume_data = resume_data
    st.session_state.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.session_state.start_time = datetime.now()
    st.session_state.messages = []
    st.session_state.show_feedback = False
    st.session_state.feedback_data = None
    
    # Initialize interview engine with new parameters
    st.session_state.interview_engine = InterviewEngine(
        role=role,
        difficulty=difficulty,
        resume_data=resume_data
    )
    
    # Get opening question
    opening = st.session_state.interview_engine.start_interview()
    st.session_state.messages.append({
        "role": "interviewer",
        "content": opening
    })
    
    st.session_state.interview_active = True
    st.session_state.page = "interview"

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
                "difficulty": st.session_state.difficulty,
                "timestamp_start": st.session_state.start_time.isoformat(),
                "duration_seconds": int(duration),
                "messages": st.session_state.messages,
                "feedback": feedback,
                "had_resume": bool(st.session_state.resume_data)
            }
            
            storage.save_interview(session_data)
        
        st.session_state.interview_active = False
        st.session_state.page = "feedback"

def display_feedback(feedback: dict):
    """Display feedback in a nice format"""
    st.header("📊 Interview Feedback")
    
    # Overall score
    overall = feedback.get("overall_score", 0)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.metric("Overall Score", f"{overall}/10")
    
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
        for strength in feedback.get("strengths", []):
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
    
    with st.expander("Needs More Work", expanded=True):
        st.write(feedback.get("needs_work", "N/A"))
    
    st.divider()
    
    # Summary
    st.subheader("📝 Summary")
    st.write(feedback.get("summary", "No summary available"))

# ===================
# PAGE: HOME
# ===================
def show_home_page():
    """Display home/welcome page"""
    st.title(Config.PAGE_TITLE)
    st.markdown("### Practice for your next interview (Project by Tanmay Khanna)")
    st.markdown("Practice interviews with resume-aware AI and get detailed feedback.")
    
    st.divider()
    
    # Quick start button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("Start Practice Session", type="primary", use_container_width=True):
            st.session_state.page = "setup"
            st.rerun()
            return  # Prevent further rendering
    
    st.divider()
    
    # Previous interviews (simplified - no stats)
    st.subheader("Recent Sessions")
    
    interviews = storage.list_interviews(limit=10)
    if interviews:
        for interview in interviews:
            with st.expander(
                f"{interview['role'].title()} ({interview.get('difficulty', 'medium').title()}) - "
                f"{interview['timestamp'][:10]} - Score: {interview.get('overall_score', 'N/A')}/10"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Duration", f"{interview.get('duration_seconds', 0)//60} min")
                with col2:
                    if st.button("View Details", key=f"view_{interview['session_id']}"):
                        session_data = storage.load_interview(interview['session_id'])
                        if session_data:
                            st.session_state.messages = session_data.get('messages', [])
                            st.session_state.feedback_data = session_data.get('feedback')
                            st.session_state.role = session_data.get('role')
                            st.session_state.page = "feedback"
                            st.rerun()
    else:
        st.info("No previous interviews. Start your first one above!")

# ===================
# PAGE: SETUP
# ===================
def show_setup_page():
    """Display interview setup page"""
    
    # Back button
    if st.button("← Back to Home"):
        st.session_state.page = "home"
        st.rerun()
        return  # Prevent further rendering
    
    st.title("Setup Your Practice Session")
    st.markdown("Configure your session")
    
    st.divider()
    
    # Step 1: Select Role
    st.subheader("Interview Type")
    role = st.radio(
        "Choose your interview type:",
        options=list(Config.INTERVIEW_ROLES.keys()),
        format_func=lambda x: Config.INTERVIEW_ROLES[x],
        horizontal=True
    )
    
    st.divider()
    
    # Step 2: Select Difficulty
    st.subheader("Difficulty")
    difficulty = st.radio(
        "Choose difficulty:",
        options=list(Config.DIFFICULTY_LEVELS.keys()),
        format_func=lambda x: Config.DIFFICULTY_LEVELS[x],
        horizontal=True
    )
    
    # Show difficulty description
    diff_descriptions = {
        "easy": "**Easy** - Helpful hints and basic questions",
        "medium": "**Medium** - Standard interview level",
        "hard": "**Hard** - Minimal help, complex questions"
    }
    st.info(diff_descriptions[difficulty])
    
    st.divider()
    
    # Step 3: Upload Resume (Optional)
    st.subheader("Resume (Optional)")
    st.markdown("Upload your resume to get personalized, resume-based questions.")
    
    uploaded_file = st.file_uploader(
        "Choose file",
        type=['pdf', 'docx', 'txt'],
        help="Supports PDF, DOCX, and TXT formats"
    )
    
    resume_data = None
    if uploaded_file:
        try:
            with st.spinner("Parsing resume..."):
                resume_data = resume_parser.parse_file(uploaded_file)
                st.success("Resume parsed successfully")
                
                # Show summary
                summary = resume_parser.generate_summary(resume_data)
                st.caption(summary)
                
                # Show preview
                with st.expander("📄 Preview Parsed Content"):
                    st.text_area(
                        "Resume Text",
                        resume_data['raw_text'][:500] + "...",
                        height=150,
                        disabled=True
                    )
                    if resume_data['skills']:
                        st.write("**Skills Found:**", ", ".join(resume_data['skills'][:10]))
        except Exception as e:
            st.error(f"Error parsing resume: {str(e)}")
            resume_data = None
    else:
        st.info("No resume uploaded. Interview will include general questions only.")
    
    st.divider()
    
    # Start button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("Begin Practice", type="primary", use_container_width=True):
            start_new_interview(role, difficulty, resume_data)
            st.rerun()
            return  # Prevent further rendering

# ===================
# PAGE: INTERVIEW
# ===================
def show_interview_page():
    """Display active interview page"""
    
    # Clean header with timer
    from datetime import datetime
    
    # Calculate elapsed time
    elapsed_seconds = 0
    if st.session_state.start_time:
        elapsed_seconds = int((datetime.now() - st.session_state.start_time).total_seconds())
    
    minutes = elapsed_seconds // 60
    seconds = elapsed_seconds % 60
    timer_display = f"{minutes:02d}:{seconds:02d}"
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.title(f"{Config.INTERVIEW_ROLES[st.session_state.role]} Interview")
    
    with col2:
        st.metric(
            "Difficulty",
            st.session_state.difficulty.title()
        )
    
    with col3:
        st.metric(
            "Time",
            timer_display
        )
    
    st.divider()
    
    # Display conversation
    for i, message in enumerate(st.session_state.messages):
        role = message["role"]
        content = message["content"]
        
        if role == "interviewer":
            with st.chat_message("assistant", avatar="👔"):
                st.write(content)
                
                # Play audio for last interviewer message only
                if i == len(st.session_state.messages) - 1:
                    play_audio(content, i)
                    
                    # Add replay button (small and subtle)
                    if st.button("Replay", key=f"replay_{i}", help="Click to replay the audio"):
                        play_audio(content, i, force=True)
        else:
            with st.chat_message("user", avatar="🙋"):
                st.write(content)
    
    # State indicator
    if not st.session_state.interview_engine.is_complete():
        st.markdown(
            '<div class="state-indicator your-turn">Your turn to respond</div>',
            unsafe_allow_html=True
        )
        
        # Word limit reminder
        if st.session_state.word_limit_reminder:
            st.caption("ℹ️ Tip: Aim for 100-200 words. Use STAR format for behavioral questions.")
        
        # Input area with voice option on the side
        user_input = st.chat_input("Type your answer here...")
        
        # Voice input button
        if st.button("Use Microphone", help="Use microphone (Chrome/Edge)", key="voice_input_btn"):
            st.session_state.show_voice_modal = True
        
        # Voice input modal
        if st.session_state.get('show_voice_modal', False):
            with st.container():
                st.markdown("### Voice Input")
                st.caption("Click mic → Speak → **Click stop button (⏹️) when done** → Auto-copies → Close modal → Paste.")
                
                # Web Speech API component
                voice_html = """
                <div style="text-align: center; padding: 20px;">
                    <button id="voiceBtn" style="
                        background: #e74c3c;
                        color: white;
                        border: none;
                        border-radius: 50%;
                        width: 80px;
                        height: 80px;
                        font-size: 40px;
                        cursor: pointer;
                        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
                    " onclick="startListening()">🎤</button>
                    <div id="voiceStatus" style="margin-top: 15px; font-size: 16px; color: #666;">
                        Click microphone to speak
                    </div>
                    <div id="voiceTranscript" style="
                        margin-top: 20px;
                        padding: 15px;
                        background: #1e1e1e;
                        color: #ffffff;
                        border: 1px solid #3498db;
                        border-radius: 8px;
                        min-height: 60px;
                        font-size: 16px;
                        display: none;
                        word-wrap: break-word;
                    "></div>
                </div>
                
                <script>
                    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
                    if (SpeechRecognition) {
                        const recognition = new SpeechRecognition();
                        recognition.continuous = true;  // Keep listening until user clicks stop
                        recognition.interimResults = true;  // Show interim results
                        recognition.lang = 'en-IN';  // Indian English accent
                        recognition.maxAlternatives = 1;
                        
                        const btn = document.getElementById('voiceBtn');
                        const status = document.getElementById('voiceStatus');
                        const transcript = document.getElementById('voiceTranscript');
                        
                        let finalTranscript = '';
                        let isListening = false;
                        
                        function startListening() {
                            console.log('[Voice] startListening called, isListening:', isListening);
                            
                            if (isListening) {
                                console.log('[Voice] Stopping recognition');
                                recognition.stop();
                                return;
                            }
                            
                            try {
                                console.log('[Voice] Starting recognition');
                                finalTranscript = '';
                                transcript.textContent = '';
                                transcript.style.display = 'none';
                                recognition.start();
                                isListening = true;
                            } catch(e) {
                                console.log('[Voice] Recognition error:', e);
                            }
                        }
                        
                        recognition.onstart = () => {
                            console.log('[Voice] onstart - Recognition started');
                            btn.textContent = '⏹️';
                            btn.style.background = '#27ae60';
                            btn.style.animation = 'pulse 1.5s infinite';
                            status.textContent = '🎤 Listening... Speak your answer. Click ⏹️ when done.';
                            status.style.color = '#27ae60';
                        };
                        
                        recognition.onresult = (event) => {
                            console.log('[Voice] onresult - Got results, resultIndex:', event.resultIndex);
                            let interimTranscript = '';
                            
                            for (let i = event.resultIndex; i < event.results.length; i++) {
                                const transcriptPiece = event.results[i][0].transcript;
                                console.log('[Voice] Result', i, 'isFinal:', event.results[i].isFinal, 'text:', transcriptPiece);
                                if (event.results[i].isFinal) {
                                    finalTranscript += transcriptPiece + ' ';
                                } else {
                                    interimTranscript += transcriptPiece;
                                }
                            }
                            
                            transcript.textContent = finalTranscript + interimTranscript;
                            transcript.style.display = 'block';
                        };
                        
                        recognition.onerror = (event) => {
                            console.log('[Voice] onerror - Error:', event.error);
                            console.log('[Voice] Full error event:', event);
                            isListening = false;
                            btn.textContent = '🎤';
                            
                            if (event.error === 'no-speech') {
                                if (!finalTranscript) {
                                    status.textContent = '❌ No speech detected. Click to try again.';
                                    console.log('[Voice] No speech detected after timeout');
                                }
                            } else if (event.error === 'not-allowed' || event.error === 'permission-denied') {
                                status.textContent = '❌ Microphone access denied. Check browser permissions.';
                                console.log('[Voice] Microphone permission denied');
                            } else if (event.error === 'network') {
                                status.textContent = '❌ Network error. Speech recognition needs internet connection.';
                                console.log('[Voice] Network error - speech API needs internet to work');
                            } else if (event.error === 'aborted') {
                                console.log('[Voice] Recognition aborted by user');
                                // User stopped, not an error
                                return;
                            } else if (event.error === 'audio-capture') {
                                status.textContent = '❌ Microphone not available. Check if another app is using it.';
                                console.log('[Voice] Audio capture error - mic in use or unavailable');
                            } else if (event.error === 'service-not-allowed') {
                                status.textContent = '❌ Speech service not allowed. Try Chrome or Edge browser.';
                                console.log('[Voice] Service not allowed - likely browser compatibility');
                            } else {
                                status.textContent = '❌ Error: ' + event.error + '. Try again.';
                                console.log('[Voice] Unknown error:', event.error);
                            }
                            status.style.color = '#e74c3c';
                            btn.style.background = '#e74c3c';
                            btn.style.animation = 'none';
                        };
                        
                        recognition.onend = () => {
                            console.log('[Voice] onend - Recognition ended, finalTranscript:', finalTranscript);
                            isListening = false;
                            btn.textContent = '🎤';
                            btn.style.background = '#e74c3c';
                            btn.style.animation = 'none';
                            
                            if (finalTranscript) {
                                status.textContent = '✅ Done! Copying to clipboard...';
                                status.style.color = '#27ae60';
                                
                                // Copy to clipboard
                                navigator.clipboard.writeText(finalTranscript.trim()).then(() => {
                                    console.log('[Voice] Copied to clipboard:', finalTranscript);
                                    status.textContent = '✅ Copied! Close modal and paste in input box (Ctrl+V).';
                                }).catch((err) => {
                                    console.log('[Voice] Clipboard copy failed:', err);
                                    status.textContent = '✅ Done! Copy the text below manually.';
                                });
                            } else {
                                status.textContent = 'Click microphone to speak';
                                status.style.color = '#666';
                            }
                        };
                    } else {
                        btn.disabled = true;
                        btn.style.opacity = '0.5';
                        status.textContent = '❌ Speech recognition not supported. Please use Chrome or Edge browser.';
                        status.style.color = '#e74c3c';
                    }
                </script>
                <style>
                    @keyframes pulse {
                        0%, 100% { box-shadow: 0 0 0 0 rgba(39, 174, 96, 0.7); }
                        50% { box-shadow: 0 0 0 15px rgba(39, 174, 96, 0); }
                    }
                </style>
                """
                
                import streamlit.components.v1 as components
                components.html(voice_html, height=250)
                
                if st.button("Close", key="close_voice_modal"):
                    st.session_state.show_voice_modal = False
                    st.rerun()
                    return
        
        if user_input:
            # Add user message
            st.session_state.messages.append({
                "role": "candidate",
                "content": user_input
            })
            
            # Show thinking indicator
            with st.spinner("Interviewer is thinking..."):
                # Get next question
                response = st.session_state.interview_engine.process_answer(user_input)
                
                st.session_state.messages.append({
                    "role": "interviewer",
                    "content": response
                })
            
            st.rerun()
            return
        
        # End interview button
        if st.button("Finish Session", type="secondary"):
            end_interview()
            st.rerun()
            return
    else:
        st.success("✨ Interview complete! Click below to see your feedback.")
        if st.button("📊 Get Detailed Feedback", type="primary"):
            end_interview()
            st.rerun()
            return

# ===================
# PAGE: FEEDBACK
# ===================
def show_feedback_page():
    """Display feedback page"""
    
    if st.session_state.feedback_data:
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
                st.session_state.page = "setup"
                st.rerun()
        with col2:
            if st.button("🏠 Back to Home", use_container_width=True):
                st.session_state.page = "home"
                st.rerun()
    else:
        st.error("No feedback data available")
        if st.button("🏠 Back to Home"):
            st.session_state.page = "home"
            st.rerun()

# ===================
# SIDEBAR (Settings)
# ===================
def show_sidebar():
    """Display sidebar with settings"""
    with st.sidebar:
        st.title("Settings")
        
        # TTS Settings
        st.subheader("Voice Responses")
        st.session_state.tts_enabled = st.checkbox(
            "Enable Voice Output",
            value=st.session_state.tts_enabled
        )
        
        st.divider()
        
        # Interview Settings
        st.subheader("Preferences")
        st.session_state.word_limit_reminder = st.checkbox(
            "Show word limit reminders",
            value=st.session_state.word_limit_reminder
        )


# ===================
# MAIN APP
# ===================
def main():
    """Main application logic"""
    
    if not validate_api_key():
        return
    
    # Show sidebar
    show_sidebar()
    
    # Route to appropriate page
    if st.session_state.page == "home":
        show_home_page()
    elif st.session_state.page == "setup":
        show_setup_page()
    elif st.session_state.page == "interview":
        show_interview_page()
        # Timer will update on user interactions (when they send messages)
        # No auto-refresh to avoid interrupting audio playback
    elif st.session_state.page == "feedback":
        show_feedback_page()

if __name__ == "__main__":
    main()

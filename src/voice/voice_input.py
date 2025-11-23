"""
Voice input component using Web Speech API
"""
import streamlit as st
import streamlit.components.v1 as components


def voice_input_button(key: str = "voice_input") -> str:
    """
    Display a microphone button that uses browser's Web Speech API
    
    Returns:
        Transcribed text if available, empty string otherwise
    """
    
    # HTML/JS for Web Speech API
    component_html = f"""
    <style>
        .voice-container {{
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 10px;
        }}
        
        .mic-button {{
            background: #3498db;
            border: none;
            border-radius: 50%;
            width: 60px;
            height: 60px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.3s;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        }}
        
        .mic-button:hover {{
            background: #2980b9;
            transform: scale(1.05);
        }}
        
        .mic-button.recording {{
            background: #e74c3c;
            animation: pulse 1.5s infinite;
        }}
        
        @keyframes pulse {{
            0%, 100% {{ box-shadow: 0 0 0 0 rgba(231, 76, 60, 0.7); }}
            50% {{ box-shadow: 0 0 0 15px rgba(231, 76, 60, 0); }}
        }}
        
        .mic-button svg {{
            width: 30px;
            height: 30px;
            fill: white;
        }}
        
        .status-text {{
            font-size: 14px;
            color: #666;
            min-height: 20px;
        }}
        
        .transcription {{
            background: #f0f0f0;
            padding: 10px;
            border-radius: 8px;
            margin-top: 10px;
            font-size: 14px;
            max-width: 400px;
            word-wrap: break-word;
        }}
    </style>
    
    <div class="voice-container">
        <button id="micButton" class="mic-button" onclick="toggleRecording()">
            <svg viewBox="0 0 24 24">
                <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
                <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
            </svg>
        </button>
        <div id="status" class="status-text">Click to speak</div>
        <div id="transcription" class="transcription" style="display: none;"></div>
    </div>
    
    <script>
        const button = document.getElementById('micButton');
        const status = document.getElementById('status');
        const transcriptionDiv = document.getElementById('transcription');
        
        let recognition;
        let isRecording = false;
        
        // Check browser support
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {{
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            recognition = new SpeechRecognition();
            
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.lang = 'en-US';
            
            recognition.onstart = function() {{
                isRecording = true;
                button.classList.add('recording');
                status.textContent = '🎤 Listening...';
                transcriptionDiv.style.display = 'none';
            }};
            
            recognition.onresult = function(event) {{
                const transcript = event.results[0][0].transcript;
                transcriptionDiv.textContent = transcript;
                transcriptionDiv.style.display = 'block';
                status.textContent = 'Transcription complete';
                
                // Send to Streamlit
                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = '{key}';
                input.value = transcript;
                document.body.appendChild(input);
                
                // Trigger update by setting a query parameter
                window.parent.postMessage({{
                    type: 'streamlit:setComponentValue',
                    value: transcript
                }}, '*');
            }};
            
            recognition.onerror = function(event) {{
                console.error('Speech recognition error:', event.error);
                status.textContent = 'Error: ' + event.error;
                button.classList.remove('recording');
                isRecording = false;
            }};
            
            recognition.onend = function() {{
                button.classList.remove('recording');
                isRecording = false;
                if (status.textContent === '🎤 Listening...') {{
                    status.textContent = 'Click to speak';
                }}
            }};
        }} else {{
            status.textContent = 'Speech recognition not supported in this browser';
            button.disabled = true;
            button.style.opacity = '0.5';
        }}
        
        function toggleRecording() {{
            if (!recognition) return;
            
            if (isRecording) {{
                recognition.stop();
            }} else {{
                recognition.start();
            }}
        }}
    </script>
    """
    
    # Render component and get result
    result = components.html(component_html, height=200)
    
    return result if result else ""


def voice_input_inline(placeholder: str = "Or click the mic to speak...") -> str:
    """
    Inline voice input that integrates with text input
    Uses Streamlit session state for communication
    """
    
    col1, col2 = st.columns([5, 1])
    
    with col2:
        if st.button("🎤", help="Click to use voice input", key="voice_btn"):
            st.session_state.show_voice_modal = True
    
    # Show voice modal if activated
    if st.session_state.get('show_voice_modal', False):
        with st.container():
            st.markdown("### 🎤 Voice Input")
            st.caption("Click the button below and start speaking (Chrome/Edge only)")
            
            # Simple JavaScript component for voice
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
                <div id="voiceStatus" style="margin-top: 15px; font-size: 16px;">Click microphone to speak</div>
                <div id="voiceTranscript" style="
                    margin-top: 20px;
                    padding: 15px;
                    background: #f0f0f0;
                    border-radius: 8px;
                    min-height: 60px;
                    font-size: 16px;
                    display: none;
                "></div>
            </div>
            
            <script>
                const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
                if (SpeechRecognition) {
                    const recognition = new SpeechRecognition();
                    recognition.continuous = false;
                    recognition.interimResults = false;
                    recognition.lang = 'en-US';
                    
                    const btn = document.getElementById('voiceBtn');
                    const status = document.getElementById('voiceStatus');
                    const transcript = document.getElementById('voiceTranscript');
                    
                    function startListening() {
                        recognition.start();
                    }
                    
                    recognition.onstart = () => {
                        btn.style.background = '#27ae60';
                        status.textContent = '🎤 Listening... Speak now!';
                    };
                    
                    recognition.onresult = (event) => {
                        const text = event.results[0][0].transcript;
                        transcript.textContent = text;
                        transcript.style.display = 'block';
                        status.textContent = '✅ Got it! Copy the text below.';
                        
                        // Try to copy to clipboard
                        navigator.clipboard.writeText(text).then(() => {
                            status.textContent = '✅ Copied to clipboard! Close this and paste in the text box.';
                        });
                    };
                    
                    recognition.onerror = (event) => {
                        status.textContent = '❌ Error: ' + event.error;
                        btn.style.background = '#e74c3c';
                    };
                    
                    recognition.onend = () => {
                        btn.style.background = '#e74c3c';
                    };
                } else {
                    document.getElementById('voiceStatus').textContent = 
                        '❌ Speech recognition not supported. Please use Chrome or Edge.';
                }
            </script>
            """
            
            components.html(voice_html, height=250)
            
            if st.button("Close", key="close_voice"):
                st.session_state.show_voice_modal = False
                st.rerun()
    
    return ""

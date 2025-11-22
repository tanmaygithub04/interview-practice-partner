# 🎤 Interview Practice Partner

An intelligent AI-powered interview coach that helps you practice for job interviews with realistic conversations and detailed feedback.

## ✨ Features

- **Multi-Role Support**: Practice for Sales, Software Engineer, Retail, or Behavioral interviews
- **Conversational AI**: Natural, adaptive questioning powered by Google Gemini
- **Detailed Feedback**: Get scored on 5 dimensions with specific strengths and improvements
- **Voice Output**: Optional text-to-speech for interviewer questions
- **Session History**: Review past interviews and track your progress
- **Adaptive Behavior**: Handles different user personas (confused, efficient, chatty, etc.)

## 🏗️ Architecture

### Tech Stack
- **Frontend**: Streamlit (localhost web UI)
- **AI Engine**: Google Gemini 1.5 (Flash for conversation, Pro for feedback)
- **Voice**: gTTS (text-to-speech), SpeechRecognition (optional)
- **Storage**: JSON file-based persistence

### Project Structure
```
interview-practice-partner/
├── app.py                      # Main Streamlit application
├── src/
│   ├── agents/                 # Interview conversation engine
│   ├── llm/                    # Gemini client and prompts
│   ├── feedback/               # Post-interview analysis
│   ├── storage/                # Session persistence
│   └── voice/                  # TTS/STT handlers
├── data/
│   ├── interviews/             # Saved interview sessions
│   └── audio_cache/            # Cached TTS audio
└── config/                     # Configuration files
```

### Design Decisions

**1. Why Streamlit?**
- Professional UI in minimal development time
- Built-in chat components perfect for interviews
- Easy to demo and screen record
- Runs locally (no deployment needed)

**2. Why Gemini?**
- User requirement (has API key)
- Excellent conversational capabilities
- Fast response with Flash model
- Deep analysis with Pro model for feedback

**3. Why Simplified Architecture?**
- 24-hour timeline requires pragmatism
- Core features prioritized over full LangGraph/NeMo implementation
- Easier to debug and extend
- Still demonstrates agentic patterns (adaptive questioning, persona detection)

## 🚀 Setup Instructions

### Prerequisites
- Python 3.8 or higher
- Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))

### Installation

1. **Clone the repository**
```bash
git clone <your-repo-url>
cd interview-practice-partner
```

2. **Create a virtual environment (recommended)**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure API key**
Create a `.env` file in the project root:
```bash
echo "GEMINI_API_KEY=your_gemini_api_key_here" > .env
```

Or copy the example:
```bash
cp .env.example .env
# Then edit .env and add your API key
```

5. **Run the application**
```bash
streamlit run app.py
```

6. **Open your browser**
The app will automatically open at `http://localhost:8501`

That's it! 🎉

## 📖 How to Use

### Starting an Interview

1. Click one of the four interview type buttons on the home screen
2. Read the opening question from the AI interviewer
3. Type your answer in the chat input
4. Continue the conversation (5-7 questions total)
5. Click "End Interview & Get Feedback" when done

### Understanding Feedback

Your feedback includes:
- **Overall Score** (1-10)
- **Individual Scores**:
  - Communication (clarity, conciseness)
  - Content Quality (examples, depth)
  - Structure (organization, STAR format)
  - Confidence (tone, assertiveness)
  - Role Fit (relevant skills/knowledge)
- **Strengths**: What you did well
- **Improvements**: Actionable advice
- **Best/Worst Answers**: Specific examples

### Reviewing Past Interviews

- View interview history on the home screen
- Click "View" to see full transcript and feedback
- Track your progress over time

## 🎯 Testing Different Personas

The system adapts to different user behaviors:

### 1. The Confused User
- Give vague answers like "I'm not sure what you mean"
- System will: Rephrase questions, provide examples, be extra patient

### 2. The Efficient User
- Give concise, direct answers
- System will: Match your pace, skip unnecessary elaboration

### 3. The Chatty User
- Give very long, detailed answers with tangents
- System will: Gently probe for specific points, keep focused

### 4. Edge Cases
- Go off-topic, give irrelevant answers
- System will: Acknowledge but redirect to interview focus

## 🎥 Demo Scenarios

For your demo video, showcase these scenarios:

1. **Sales Interview** (Confused User)
   - Start interview
   - Give vague answer to first question
   - See system provide helpful guidance
   - Recover with better answer

2. **Engineering Interview** (Efficient User)
   - Quick, technical responses
   - See adaptive follow-ups

3. **Retail Interview** (Chatty User)
   - Long-winded story
   - See gentle redirection

4. **Show Feedback**
   - Complete interview
   - Display detailed feedback screen
   - Highlight score breakdown

5. **History Feature**
   - Show multiple past interviews
   - View saved feedback

## ⚙️ Configuration

Edit `src/config.py` to customize:
- `MIN_QUESTIONS` / `MAX_QUESTIONS`: Interview length
- `GEMINI_MODEL`: Switch between Flash/Pro
- `GEMINI_TEMPERATURE`: Adjust creativity (0.0-1.0)
- `TTS_LANGUAGE`: Change voice language

## 🐛 Troubleshooting

### "GEMINI_API_KEY not found"
- Make sure `.env` file exists in project root
- Check that the API key is valid
- Restart the Streamlit app after adding the key

### Voice Output Not Working
- Check that gTTS is installed: `pip install gtts`
- Ensure audio cache directory exists
- Try disabling TTS in sidebar settings

### Slow Response Times
- Switch to Gemini Flash model (default)
- Check internet connection
- Consider reducing `GEMINI_MAX_TOKENS` in config

## 📊 Agentic Behaviors Implemented

### Adaptive Questioning
- Analyzes answer quality (length, specificity)
- Adjusts difficulty based on responses
- Provides follow-ups when answers are vague

### Persona Detection
- Identifies confused users → provides clarification
- Recognizes nervous candidates → offers encouragement
- Handles chatty users → focuses responses

### Context Awareness
- Remembers previous answers
- Builds on earlier topics
- References past examples in follow-ups

### Conversation Quality
- Natural, professional tone
- Appropriate pacing
- Encouragement when needed
- Clear redirection when off-topic

## 🔬 Technical Implementation

### Interview Engine
- State tracking (question count, answer quality)
- Answer analysis (length, uncertainty markers)
- Adaptive probing logic
- Closing detection

### Feedback Analyzer
- Uses Gemini Pro for deeper analysis
- Structured JSON output
- Fallback for robustness
- 5-dimension scoring

### Storage Manager
- JSON-based persistence
- Session metadata tracking
- Statistics aggregation
- History management

## 📝 Future Enhancements

Given more time, these features could be added:

1. **Full LangGraph Integration**
   - Explicit state machine with nodes
   - Better flow visualization
   - Easier debugging

2. **NeMo Guardrails**
   -Jailbreak prevention
   - Topic enforcement
   - Output filtering

3. **Voice Input**
   - Real-time speech-to-text
   - Browser microphone integration
   - Audio recording playback

4. **Advanced Analytics**
   - Progress tracking over time
   - Weakness identification
   - Personalized practice recommendations

5. **More Interview Types**
   - Technical coding challenges
   - Case interviews
   - Executive leadership

## 📄 License

MIT License - feel free to use and modify

## 🙏 Acknowledgments

- Google Gemini for the AI engine
- Streamlit for the amazing framework
- gTTS for text-to-speech capabilities

---

Built with ❤️ for better interview preparation

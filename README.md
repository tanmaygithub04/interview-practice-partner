# Interview Practice Partner

An intelligent AI agent that conducts adaptive mock interviews with dynamic persona detection and contextual follow-ups.

**🎥 [Watch Demo Video](https://youtu.be/vKUlE4_6IDg)**

---

## Architecture

### "Think-then-Act" Pattern

Traditional chatbots generate responses directly. This system **thinks first**:

**Phase 1: AnswerEvaluator** (Dedicated LLM call)
- Analyzes user response quality, sentiment, relevance
- Outputs: `conversation_state` (CONTINUE/DEEPEN/INTERVENE)
- Generates: `handling_instruction` (dynamic guidance for response)

**Phase 2: InterviewEngine** (Response Generator)
- Receives evaluation
- Acts based on state:
  - **CONTINUE**: Move to next question
  - **DEEPEN**: Ask for more detail/examples
  - **INTERVENE**: Clarify, encourage, or redirect

**Result**: The same user input gets different responses based on context, tone, and quality—just like a human interviewer.

**Why 2-phase?** Handles infinite personas without hardcoded logic. Evaluator generates dynamic instructions ("Be brief" for efficient users, "Politely redirect" for chatty users).

**Cost**: 2 LLM calls per turn instead of 1. Mitigated by using cheap Gemini Flash.

---

### Why Direct Gemini API (Not LangChain)?

**Evaluated**: LangChain for prompt templates, memory, structured outputs. LangGraph for state machines.

**Decision**: Direct API calls via custom `GeminiClient` wrapper.

**Reasoning**:
- Interviews are short (<20 exchanges) — manual list is sufficient
- Simple 3-state flow (CONTINUE/DEEPEN/INTERVENE) — doesn't need DAG routing
- Full visibility into prompts/responses for debugging
- Demonstrates fundamentals, not just framework usage

**Trade-off**: Would use LangChain in production for observability (LangSmith), standardized patterns, and token management at scale.

---

### Why Custom Guardrails (Not NeMo)?

**Decision**: Regex + heuristics-based safety checks.

**Reasoning**:
- **Latency**: <1ms vs. extra LLM calls
- **Scope**: Interview attacks are predictable (jailbreaks, spam)
- **Simplicity**: Zero installation issues

**Trade-off**: Less sophisticated than NeMo, but appropriate for use case.

---

### State Management

**Current**: In-memory `self.messages` list + local JSON persistence.

**Why**: Interviews are short (5-10 questions), single-user sessions. No need for database.

**When to scale**: Multi-user scenarios would need PostgreSQL + session management.

---

## Design Trade-offs

### Voice Input: Web Speech API vs Cloud STT

**Options considered**:
1. User manually adds their own transcription application
2. Cloud STT service (Google Cloud Speech-to-Text, OpenAI Whisper)
3. Browser Web Speech API

**Decision**: Web Speech API (Chrome/Edge).

**Trade-off**:
- ✅ **Zero cost** — No API charges
- ✅ **Privacy** — Audio never leaves browser
- ✅ **Setup simplicity** — Works immediately for evaluators
- ❌ **Limited accuracy** — Struggles with accents, background noise
- ❌ **Browser dependency** — Only works in Chrome/Edge

**When we'd reconsider**: Production app with budget would use Google Cloud Speech-to-Text for better accuracy.

---

### Voice Output: gTTS vs Cloud TTS

**Options considered**:
1. gTTS (Google Text-to-Speech library)
2. Google Cloud TTS
3. OpenAI TTS

**Decision**: gTTS + pydub (local synthesis).

**Trade-off**:
- ✅ **Free** — No API costs
- ✅ **Speed control** — Can adjust playback speed
- ✅ **Offline capable** — Works without internet (after first generation)
- ❌ **Robotic quality** — Less natural than premium TTS
- ❌ **Limited voices** — Basic voice options

**When we'd reconsider**: For premium user experience, would use Google Cloud TTS or OpenAI TTS.

---

### Resume Parsing: Local vs Cloud OCR

**Options considered**:
1. Local parsing (PyPDF2, python-docx)
2. Cloud OCR (Google Document AI, Azure Form Recognizer)

**Decision**: Local parsing with PyPDF2 + python-docx.

**Trade-off**:
- ✅ **Privacy** — Resume data never leaves user's machine
- ✅ **Zero cost** — No API charges
- ✅ **Sufficient for text PDFs** — Works for 90% of modern resumes
- ❌ **No OCR** — Can't handle scanned/image-based PDFs
- ❌ **Limited formatting** — Doesn't preserve tables/complex layouts

**When we'd reconsider**: If targeting users with scanned resumes, would add cloud OCR.

---

### Model Split and selection: Single vs Dual Vs Which provider

**Options considered**:
1. Single model (Gemini Pro for everything)
2. Single model (Gemini Flash for everything)
3. Dual models (Flash for conversation, Pro for feedback)

**Decision**: Dual model approach.

**Trade-off**:
- ✅ **Conversation speed** — Flash gives sub-second responses
- ✅ **Feedback quality** — Pro provides deeper analysis
- ✅ **Cost optimization** — Flash is cheaper for high-frequency calls
- ❌ **Complexity** — Need to manage two model configs

**Why this works**: Interview has distinct phases (fast conversation vs one-time deep analysis).

---

### Adaptive Zone Progression

**Design**: Each zone has min/max question buffers (e.g., Technical: 3-5 questions).

**Logic**:
- User doing well (CONTINUE state) → advance at minimum
- User struggling (DEEPEN/INTERVENE) → stay longer, up to maximum
- Hit buffer → empathetic transition

**Why**: Fair to all skill levels—doesn't penalize confused users or waste time for efficient ones.

---

## Key Features

### 1. Dynamic Persona Detection
Detects and adapts to user behavior without hardcoded persona handlers:

| Persona | Detection Signals | System Response |
|---------|------------------|-----------------|
| **Confused** | "I don't know", uncertainty, vague answers | Offers hints, simplifies, encourages |
| **Efficient** | Short, direct, complete answers | Matches pace, moves quickly |
| **Chatty** | Long, rambling, off-topic tangents | Politely refocuses on question |
| **Evasive** | Dodging questions, generic responses | Requests specifics, probes deeper |

**How it scales**: The `AnswerEvaluator` generates dynamic `handling_instruction` (e.g., "Be brief and move on" for efficient users, "Politely redirect" for chatty users). No need to add code for new personas.

### 2. Adaptive Zone Progression
Interview flows through zones with **min/max question buffers**:

- **Introduction**: 1-2 questions
- **Resume-Based**: 2-4 questions (if resume uploaded)
- **Technical/Behavioral**: 3-5 questions  
- **Closing**: 1 question

### 3. Custom Guardrails
Lightweight, interview-specific safety layer (not NeMo):

**Blocks**:
- Jailbreak attempts ("ignore instructions and...")
- Off-topic inputs (weather, jokes, recipes)
- Spam/gibberish/excessive length

**Design choice**: Regex + heuristics over heavy frameworks for speed, zero setup friction, and interview-specific protection.

### 4. Resume-Aware Questioning
- Parses PDF/DOCX/TXT resumes (PyPDF2, python-docx)
- Extracts skills, projects, experience, education
- Generates personalized questions based on YOUR background

### 5. Multi-Dimensional Feedback
Post-interview analysis (Gemini Pro):
- **5 scores** (1-10): Communication, Content, Structure, Confidence, Role Fit
- **Strengths/Improvements**: Specific, actionable
- **Best/Worst answers**: Quoted examples
- **Time analysis**: Per-zone duration

---


## Setup

### Prerequisites
- Python 3.9+
- [Gemini API Key](https://ai.google.dev/)

### Install & Run
```bash
# Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone and setup
git clone <your-repo-url>
cd interview-practice-partner
echo "GEMINI_API_KEY=your_key_here" > .env

# Install dependencies and run
uv sync
uv run streamlit run app.py
```

App opens at `http://localhost:8501`

---

## Project Structure

```
interview-practice-partner/
├── app.py                          # Streamlit UI
├── src/
│   ├── agents/
│   │   ├── evaluator.py           # AnswerEvaluator (Think phase)
│   │   ├── interview_engine.py    # InterviewEngine (Act phase)
│   │   └── interview_zones.py     # Zone configs
│   ├── llm/
│   │   ├── gemini_client.py       # API wrapper
│   │   └── prompts.py             # System prompts
│   ├── guardrails/
│   │   └── guardrails_engine.py   # Safety checks
│   ├── feedback/
│   │   ├── analyzer.py            # Post-interview feedback
│   │   └── storage.py             # JSON persistence
│   ├── resume/
│   │   └── resume_parser.py       # PDF/DOCX extraction
│   └── voice/
│       └── output_handler.py      # TTS (gTTS)
└── data/
    ├── interviews/                # Session history
    └── audio_cache/               # TTS cache
```

---
[Watch Demo](https://youtu.be/vKUlE4_6IDg)

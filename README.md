# Interview Practice Partner

An intelligent AI agent that conducts adaptive mock interviews with dynamic persona detection and contextual follow-ups.

**🎥 [Watch Demo Video](https://youtu.be/vKUlE4_6IDg)**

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

**Logic**:
- User doing well (CONTINUE state) → Advance at minimum
- User struggling (DEEPEN/INTERVENE) → Stay longer, up to maximum
- Hit buffer limit → Empathetic transition ("Let's switch gears...")

**Why it matters**: Fair to all skill levels—doesn't penalize confused users or waste time for efficient ones.

### 3. Custom Guardrails Engine
Lightweight, interview-specific safety layer (not NeMo):
- **Blocks**: Jailbreak attempts, off-topic inputs, spam/gibberish
- **Design choice**: Regex + heuristics over heavy frameworks for speed and zero setup friction.

### 4. Resume-Aware Questioning
- Parses PDF/DOCX/TXT resumes locally
- Extracts skills, projects, experience
- Generates personalized questions based on YOUR background

### 5. Multi-Dimensional Feedback
Post-interview analysis (Gemini Pro):
- **5 scores** (1-10): Communication, Content, Structure, Confidence, Role Fit
- **Strengths/Improvements**: Specific, actionable
- **Best/Worst answers**: Quoted examples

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

## Design Trade-offs & Engineering Decisions

### 1. LLM Framework: Direct API vs LangChain/LangGraph

**Decision**: Direct Gemini API calls via custom `GeminiClient` wrapper.

**Why NOT LangChain**:
- **Interviews are short** (<20 messages) — manual message list is sufficient
- **Full debugging visibility** — can print exact prompts/responses
- **Zero setup friction** — evaluators don't need to install langchain ecosystem
- **Demonstrates fundamentals** — shows understanding of LLM patterns, not just framework usage

**Why NOT LangGraph**:
- **State machine is simple** — 3 states (CONTINUE/DEEPEN/INTERVENE), linear flow
- **No complex branching** — interview is sequential, not a DAG
- **Overkill for scope** — LangGraph shines for multi-agent systems with complex routing

**Trade-off**: Would use LangChain in production for observability (LangSmith), standardized patterns, and token management at scale.

### 2. Guardrails: Custom vs NeMo

**Decision**: Regex + heuristics-based safety checks.

**Reasoning**:
- **Latency**: <1ms vs. extra LLM calls
- **Scope**: Interview attacks are predictable (jailbreaks, spam)
- **Simplicity**: Zero installation issues

**Trade-off**: Less sophisticated than NeMo, but appropriate for use case.

### 3. State Management: In-Memory vs Database

**Decision**: In-memory `self.messages` list + local JSON persistence.

**Reasoning**:
- **Interviews are short** (5-10 questions), single-user sessions
- **No concurrency issues**
- **No need for database overhead** for a demo

**When to scale**: Multi-user scenarios would need PostgreSQL + session management.

### 4. Voice Input: Web Speech API vs Cloud STT

**Decision**: Web Speech API (Chrome/Edge).

**Trade-off**:
- ✅ **Zero cost** — No API charges
- ✅ **Privacy** — Audio never leaves browser
- ✅ **Setup simplicity** — Works immediately for evaluators
- ❌ **Limited accuracy** — Struggles with accents, background noise
- ❌ **Browser dependency** — Only works in Chrome/Edge

**When we'd reconsider**: Production app with budget would use Google Cloud Speech-to-Text for better accuracy.

### 5. Voice Output: gTTS vs Cloud TTS

**Decision**: gTTS + pydub (local synthesis).

**Trade-off**:
- ✅ **Free** — No API costs
- ✅ **Speed control** — Can adjust playback speed
- ✅ **Offline capable** — Works without internet (after first generation)
- ❌ **Robotic quality** — Less natural than premium TTS

**When we'd reconsider**: For premium user experience, would use Google Cloud TTS or OpenAI TTS.

### 6. Resume Parsing: Local vs Cloud OCR

**Decision**: Local parsing with PyPDF2 + python-docx.

**Trade-off**:
- ✅ **Privacy** — Resume data never leaves user's machine
- ✅ **Zero cost** — No API charges
- ✅ **Sufficient for text PDFs** — Works for 90% of modern resumes
- ❌ **No OCR** — Can't handle scanned/image-based PDFs

**When we'd reconsider**: If targeting users with scanned resumes, would add cloud OCR.

### 7. Model Split: Single vs Dual

**Decision**: Dual model approach (Flash for conversation, Pro for feedback).

**Trade-off**:
- ✅ **Conversation speed** — Flash gives sub-second responses
- ✅ **Feedback quality** — Pro provides deeper analysis
- ✅ **Cost optimization** — Flash is cheaper for high-frequency calls
- ❌ **Complexity** — Need to manage two model configs

**Why this works**: Interview has distinct phases (fast conversation vs one-time deep analysis).

### 8. Adaptive Zone Progression

**Design**: Each zone has min/max question buffers (e.g., Technical: 3-5 questions).

**Logic**:
- User doing well (CONTINUE state) → advance at minimum
- User struggling (DEEPEN/INTERVENE) → stay longer, up to maximum
- Hit buffer → empathetic transition

**Why**: Fair to all skill levels—doesn't penalize confused users or waste time for efficient ones.

---

Built for **Eightfold Interview Challenge** | [Watch Demo](https://youtu.be/vKUlE4_6IDg)

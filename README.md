# EduAI — AI-Powered University Learning Management Platform

EduAI is a full-stack university learning management system engineered with FastAPI, SQLAlchemy (SQLite WAL / PostgreSQL), React + TypeScript + Tailwind CSS, local or cloud LLM inference, multi-scene FFmpeg/gTTS lecture generation, hybrid semantic/lexical RAG tutoring, and automated adaptive remediation.

---

## Core Platform Architecture & Implemented Features

1. **Four-Role University Access Control (RBAC)**
   - **Student**: Course catalog, enrollment, structured chapter/lesson reader, multi-scene MP4 & interactive slide player with WebVTT captions, timer/navigator/autosave quizzes, DB-persisted multi-turn RAG AI Tutor, adaptive concept remediation, progress tracking, notifications, and verifiable PDF certificates.
   - **Teacher / Faculty**: Expanded AI Course Synthesis Studio (syllabus domains, semester/year, learning objectives, topic tags, difficulty, prompt, PDF/TXT uploads), full Course & Chapter Builder Studio (edit course details, edit hierarchical lessons & topics, add/delete/reorder chapters, regenerate individual chapters or artifacts, retry failed chapters), analytics with CSV export, and voice/portrait media profile uploads.
   - **Department Head (HOD)**: Real departmental analytics, faculty roster metrics, syllabus inspection modal, and course approval/revision workflow.
   - **University Administrator**: Institution branding & settings, departments management, user role/status directory, bulk CSV cohort enrollment, and real-time AI/storage/DB system health telemetry.
2. **Batch-per-Chapter AI Course Synthesis & Multi-Scene Video Pipeline**
   - Generates top-level `Course -> Module -> Chapter -> Lesson -> Topic` syllabus outlines and batch-synthesizes detailed multi-lesson chapters (`800–1,500` words) via Groq or local Ollama (`llama3.2:latest`).
   - Synthesizes multi-scene slides with custom Pillow conceptual diagrams (flowcharts, architectures, code/formula panels), per-scene `gTTS` audio calibrated by `ffprobe`, synchronized WebVTT subtitles, and H.264/AAC MP4 output (with interactive slide + Web Speech playback fallback if FFmpeg is absent).
3. **Course-Grounded RAG Tutor & Adaptive Engine**
   - Hybrid retrieval combining Ollama `nomic-embed-text:latest` dense cosine similarity + BM25 lexical scoring (transparently falling back to `keyword_bm25` when embeddings are unavailable) with persisted `ChatConversation` and `ChatMessage` history.
   - Reconciled `< 50%` weak-concept detection calculating true historical student accuracy and generating topic-grounded remediation micro-lessons, revision sheets, and diagnostic checks.

---

## Environment Configuration

Copy `.env.example` to `.env` in the repository root:

```bash
cp .env.example .env
```

Key settings in `.env`:
- `AI_PROVIDER=auto`: Uses Groq (`GROQ_API_KEY`) when provided, automatically falling back to local Ollama (`OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=llama3.2:latest`, `OLLAMA_EMBED_MODEL=nomic-embed-text:latest`), or set `AI_PROVIDER=local` for deterministic offline testing.
- `ALLOW_DEMO_AUTOLOGIN=true`: Enables server-gated one-click evaluator login in development; set `false` in production.

---

## Running Locally

### 1. Backend Setup, Migration & Seed Data
```bash
# Install backend dependencies into backend/venv (Python 3.11+)
source backend/venv/bin/activate
pip install -r backend/requirements.txt

# Apply non-destructive schema migrations
PYTHONPATH=backend backend/venv/bin/python backend/migrations/migrate.py

# Seed/enrich sample university courses, quizzes, notes, videos & accounts non-destructively
PYTHONPATH=backend backend/venv/bin/python -m app.db.seed

# Start FastAPI backend on port 8000
PYTHONPATH=backend backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs: `http://127.0.0.1:8000/api/v1/docs`

### 2. Frontend Setup & Production Build
```bash
cd frontend
npm install
npm run dev       # Development server on http://localhost:5173
npm run build     # Type-check & Vite production bundle
```

---

## Seeded Demo Accounts (Development Only)

| Role | Email | Password |
| :--- | :--- | :--- |
| **University Admin** | `admin@eduai.edu` | `admin123` |
| **Department Head (HOD)** | `hod.cs@eduai.edu` | `hod123` |
| **Teacher (Faculty)** | `teacher.alan@eduai.edu` | `teacher123` |
| **Teacher (Faculty)** | `teacher.ada@eduai.edu` | `teacher123` |
| **Student** | `student1@eduai.edu` | `student123` |

---

## Verification & Automated Tests

```bash
# 1. Core API & Extended Feature Integration Suites (deterministic offline AI mode)
AI_PROVIDER=local PYTHONPATH=backend backend/venv/bin/pytest backend/tests/test_eduai.py backend/tests/test_eduai_extended.py -v

# 2. Live 20-Question Course-Grounded RAG AI Tutor Evaluation (requires Ollama or Groq active)
PYTHONPATH=backend backend/venv/bin/python backend/tests/test_rag_20_questions.py

# 3. Frontend Production Type-Check & Build
cd frontend && npm run build
```

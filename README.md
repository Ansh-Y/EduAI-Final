# EduAI — AI-Powered University Learning Management Platform

EduAI is a full-stack university learning management system engineered with FastAPI, SQLAlchemy (SQLite WAL / PostgreSQL), React + TypeScript + Tailwind CSS, local or cloud LLM inference, multi-scene FFmpeg/gTTS lecture generation, hybrid semantic/lexical RAG tutoring, and automated adaptive remediation.

---

## Live Deployment & Public URLs

| Component | Service / Tier | Live Endpoint |
| :--- | :--- | :--- |
| **Frontend (React/Vite SPA)** | Vercel Hobby (Free) | https://eduai-final.vercel.app |
| **Backend API (FastAPI + FFmpeg Docker)** | Render Web Service (Free) | https://eduai-api-k5lz.onrender.com |
| **Interactive API Docs (Swagger / OpenAPI)** | FastAPI Swagger UI | https://eduai-api-k5lz.onrender.com/api/v1/docs |
| **PostgreSQL Database** | Neon Serverless Postgres 18 (Free) | Managed cloud instance (`eduai-platform`, `aws-ap-southeast-1`) |
| **Persistent Object Storage** | Neon Private S3 Bucket (`eduai-storage`) | AWS SigV4 path-style S3 storage for MP4s, slides, VTT captions, voices & portraits |

### Production Deployment Architecture

```text
User Browser
   │
   ├──▶ Vercel Edge CDN (https://eduai-final.vercel.app)
   │       Serves static React + TypeScript + Tailwind SPA (SPA fallback -> /index.html)
   │
   └──▶ Render Docker Container (https://eduai-api-k5lz.onrender.com)
           FastAPI + Uvicorn + FFmpeg + ReportLab + python-docx + gTTS
           ├──▶ Neon PostgreSQL 18 (pooled SSL connection via DATABASE_URL)
           ├──▶ Neon Object Storage S3 (`eduai-storage` via boto3 lazy cache + upload)
           └──▶ Groq Cloud API (`llama-3.3-70b-versatile`) when GROQ_API_KEY is configured
                (Transparently degrades to structured deterministic curriculum/RAG fallback if unset)
```

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Zustand, TanStack Query, React Router, Lucide React, Zod
- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2, Uvicorn, ReportLab (PDF notes & certificates), python-docx (Word notes)
- **Database & Persistent Storage**: PostgreSQL 18 (Neon Free Tier) in cloud / SQLite WAL locally; S3-compatible object storage (`boto3`) with local directory fallback
- **Media & Video Synthesis**: Pillow (conceptual diagram rendering), gTTS (speech synthesis), FFmpeg + ffprobe (H.264/AAC multi-scene MP4 composition & WebVTT subtitle generation)
- **AI Inference**: Groq Cloud API (`llama-3.3-70b-versatile`) or local Ollama (`llama3.2:latest` + `nomic-embed-text:latest`), with transparent deterministic offline fallback

---

## Known Free-Tier Limitations

1. **Render Free Cold Starts**: The Render Free web tier spins down after ~15 minutes of inactivity; the first request after idle takes ~30–60 seconds to wake up.
2. **Resource Constraints (512 MB RAM / Shared CPU)**: Render Free instances cannot run heavy local GPU models (SadTalker, Coqui XTTS-v2, or local Ollama LLMs). Lecture narration uses `gTTS` + FFmpeg 2D slide/diagram composition (`720p` multi-scene H.264/AAC MP4). Heavy `VIDEO` rendering requests are throttled cleanly and persisted in S3 (`eduai-storage`) with lazy local caching so restarts never lose generated media.
3. **Cloud LLM Requirement (`GROQ_API_KEY`)**: Because `localhost:11434` (Ollama) is not reachable inside a cloud container, live generative LLM outputs require setting a valid free `GROQ_API_KEY` environment variable on the backend host. When `GROQ_API_KEY` is unset, `AI_PROVIDER=auto` explicitly uses the built-in deterministic curriculum/assessment/RAG fallback and reports `provider: "local_deterministic_fallback"` rather than simulating a cloud LLM call.
4. **Demo Convenience Auth**: `ALLOW_DEMO_AUTOLOGIN=true` enables one-click demo evaluation buttons for live faculty demonstrations; set `ALLOW_DEMO_AUTOLOGIN=false` before strict production rollout.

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

Key variables documented in `.env.example`:
- **Security & Debug**: `SECRET_KEY` (required random >=32-char string in production), `ACCESS_TOKEN_EXPIRE_MINUTES`, `DEBUG=false`, `ALLOW_DEMO_AUTOLOGIN` (`false` in strict production).
- **Database**: `DATABASE_URL` (`sqlite:///./backend/eduai.db` locally, or Neon/Supabase PostgreSQL SSL connection string in production).
- **CORS & Hosting URLs**: `FRONTEND_URL`, `BACKEND_URL`, `CORS_ORIGINS`, `CORS_ORIGIN_REGEX`, and frontend build env `VITE_API_URL` (`https://eduai-api-k5lz.onrender.com/api/v1`).
- **AI Providers**: `AI_PROVIDER` (`auto` | `groq` | `ollama` | `local`), `GROQ_API_KEY`, `GROQ_MODEL` (`llama-3.3-70b-versatile`), `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_EMBED_MODEL`, `AI_TIMEOUT_SECONDS`.
- **S3 Persistent Storage**: `S3_BUCKET_NAME`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`, `AWS_REGION` (required in production so videos/slides/portraits/voices survive container restarts).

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

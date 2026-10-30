# EduAI Architecture Specification

## 1. System Overview
EduAI is an enterprise-grade university learning management system designed to automate the complete academic lifecycle: course curriculum generation, multi-format artifact compilation (lecture videos, summary videos, ReportLab PDFs, python-docx notes, Bloom's taxonomy quizzes), student telemetry, and adaptive learning remediation.

```mermaid
flowchart TD
    subgraph Client ["Frontend (React 18 + TypeScript + Vite)"]
        UI["Modern Editorial Academic UI"]
        AuthStore["Zustand Auth Store (JWT & Theme Persistence)"]
        Player["Video Player (0.75x-2x, VTT Subtitles)"]
        RAG["Ask Anything Assistant"]
    end

    subgraph Server ["Backend (FastAPI + Python 3.11)"]
        Router["API Gateway /api/v1"]
        Auth["JWT & Role Authorization (Admin, HOD, Teacher, Student)"]
        CourseEngine["6-Artifact Generation Pipeline"]
        Eval["Semantic Short-Answer Evaluator"]
        Adaptive["Adaptive Remediation Engine"]
        Events["11 Feedback Events (FB-01 to FB-11)"]
    end

    subgraph AI ["AI & Media Synthesis Providers"]
        Groq["Groq Cloud LLM (Llama-3.3-70B)"]
        Ollama["Ollama Local Fallback"]
        FFmpeg["FFmpeg Video & Subtitle Pipeline"]
        gTTS["Vocal Narration TTS"]
        ReportLab["ReportLab PDF Engine"]
        Docx["python-docx Document Engine"]
    end

    subgraph Storage ["Persistence & Storage"]
        DB[(PostgreSQL / Supabase Schema)]
        FS["Media & Artifact Storage (storage/)"]
    end

    Client -->|REST & WebSockets| Server
    Server --> AI
    Server --> Storage
```

---

## 2. Six-Artifact Generation Pipeline
For each generated course section, the pipeline asynchronously compiles 6 distinct learning artifacts with persistent state tracking in the database:
1. **Section Script**: Structured JSON defining learning objectives, axiomatic definitions, mathematical formulas, practical code examples, Bloom's taxonomy level, exam importance (1-10), and verbatim lecture narration.
2. **Main Lesson Video**: High-definition MP4 synthesized via FFmpeg, combining vocal audio narration, branded editorial slides, and synchronized WebVTT subtitles.
3. **Summary Video**: 2-3 minute recap MP4 highlighting core concepts and chapter markers.
4. **Smart Notes PDF**: ReportLab compiled document with university typography, page numbering, headers, footers, formula callout boxes, and examination checklists.
5. **Smart Notes DOCX**: Editable Word document generated via `python-docx` using standard typography and tables.
6. **Per-Section Quiz**: 8-12 assessment questions spanning MCQ, True/False, Fill in blanks, and Short Answer evaluated via LLM semantics.

---

## 3. Visual Identity: Modern Editorial Academic
The user interface combines Swiss-inspired editorial discipline, modern university publishing, and minimal productivity architecture:
- **Palette**: Warm ivory (`#F7F6F2`), paper white (`#FFFFFF`), deep ink (`#202421`), muted graphite (`#747A75`), forest green (`#245B49`), burnt orange (`#D8794A`), soft sage (`#E3EAE2`).
- **Dark Mode**: Deep charcoal (`#171B19`), muted terracotta (`#D98A69`), sage green (`#91B99D`).
- **Typography**: Editorial serifs for headlines, Manrope/Inter for interface, JetBrains Mono for metadata and code.
- **Persistence**: Instantaneous theme toggle saved in `localStorage` with zero flash.

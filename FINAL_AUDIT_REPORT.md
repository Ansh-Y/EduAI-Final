# EduAI Platform — Final Engineering Audit & Verification Report

**Workspace:** `/Users/ansh/Desktop/EduAI-Final`
**Stack:** FastAPI + SQLAlchemy + SQLite WAL / PostgreSQL | React + TypeScript + Vite + Tailwind CSS | Ollama (`llama3.2:latest`, `nomic-embed-text:latest`) / Groq API | FFmpeg + `ffprobe` + Pillow + `gTTS` + ReportLab + `python-docx`
**Database Backup:** Preserved original baseline snapshot at `backend/eduai.db.backup` (`778,240` bytes) prior to non-destructive additive migrations.

---

## 1. Root Causes Identified & Resolved

1. **Silent AI Fallback to ML Boilerplate Across All Endpoints**
   - **Root Cause:** `.env` did not exist, `config.py` defaulted `OLLAMA_MODEL="llama3"`, and `AIProvider` in `backend/app/ai/provider.py` used a `10.0s` Ollama HTTP timeout without `/api/tags` discovery or JSON-mode enforcement. Local Ollama actually hosts `llama3.2:latest` (`2.0 GB`) and `nomic-embed-text:latest` (`274 MB`), causing requests to 404/timeout and silently fall through to hardcoded Machine Learning templates (`L2 regularization`, `Precision = TP/(TP+FP)`, `"invariant properties hold..."`).
   - **Resolution:** Created gitignored `.env` and updated `.env.example`, `backend/app/core/config.py`, and `backend/app/ai/provider.py` with `AI_PROVIDER=auto`, automatic `/api/tags` model discovery, `180s` configurable Ollama timeout, `"format": "json"` / `response_format` JSON enforcement + repair pass, 429 retry/backoff, `generate_text_with_meta`, `generate_json_with_meta`, `check_health`, and `embed_texts`.

2. **Shallow Single-Prompt Chapters & Missing Syllabus Hierarchy**
   - **Root Cause:** `course_generator.py` generated all chapters in a single JSON call without `lessons` or `topics`, yielding 1-sentence descriptions on seeded courses and `word_count = 0`.
   - **Resolution:** Upgraded `backend/app/ai/course_generator.py`, `backend/app/services/pipeline_service.py`, `backend/app/services/pdf_generator.py`, `backend/app/services/docx_generator.py`, `backend/app/api/endpoints/courses.py`, and `backend/app/api/endpoints/sections.py` to generate an explicit `Course -> Module -> Chapter -> Lesson -> Topic` syllabus outline (`generate_course_outline`) followed by batch-per-chapter two-stage generation (`generate_detailed_chapter`), defensive schema normalization, non-destructive additive schema columns (`semester_or_year`, `pedagogical_objectives`, `topics_list_json`, `difficulty_preference`, `assessment_preferences`, `additional_instructions`, `syllabus_outline_json`, `module_title`, `generation_status`, `generation_error`, `word_count`), per-chapter error isolation with `/courses/{id}/retry-failed`, and full CRUD/reorder/regeneration endpoints.

3. **Single-Frame Truncated Video Generation**
   - **Root Cause:** `video_generator.py` rendered 1 static PNG slide paired with `narration_script[:1200]`.
   - **Resolution:** Rebuilt `backend/app/services/video_generator.py` cleanly into a multi-scene educational pipeline (`build_video_scenes`, `render_scene_slide`, parallel per-scene `gTTS` synthesis + `ffprobe` timing calibration, custom diagrams for `flowchart`, `architecture`, `code`, `formula`, and `comparison`, synchronized `.vtt` subtitle tracks via `generate_vtt_from_scene_timings`, parallel ultrafast H.264/AAC encoding, concatenation, and `ffprobe` stream/duration validation), plus interactive multi-scene slide+speech playback (`generate_interactive_scene_manifest`) stored in `GeneratedArtifact.content_json`.

4. **Non-Persisted RAG Chat & Hardcoded Fallback Answers**
   - **Root Cause:** `chat.py` had no DB persistence and `rag.py` truncated context and returned fabricated answers when AI calls failed.
   - **Resolution:** Added `ChatConversation` and `ChatMessage` tables in `backend/app/models/entities.py`, rebuilt `backend/app/ai/rag.py` with hierarchical chunking (`lesson -> chapter -> overview -> uploaded material`) and hybrid retrieval combining dense embeddings (`nomic-embed-text:latest` cosine similarity) + lexical scoring (falling back transparently to `keyword_bm25` without claiming vector search when offline), added honest excerpt-only error disclosure when LLMs fail, and exposed `GET /chat/conversations`, `GET /chat/conversations/{id}/messages`, and `DELETE /chat/conversations/{id}` in `backend/app/api/endpoints/chat.py`.

5. **Critical Quiz Grading, Adaptive Remediation, Progress & Security Defects**
   - **Fill-in-Blank Empty String Bug (`quizzes.py`):** Replaced `clean_student in clean_correct` (which evaluated `"" in "sigmoid"` as `True`) with explicit empty-input rejection (`False`), normalization, and whole-phrase matching.
   - **Cross-Student `FB-11` & Adaptive Leakage (`quizzes.py`, `adaptive.py`):** Scoped failed-attempt queries strictly via `QuizAttempt.student_id == current_user.id` and enforced ownership checks on `POST /adaptive/submit-mini-quiz`.
   - **Adaptive Threshold & Non-ML Fallbacks (`adaptive.py`, `adaptive_engine.py`):** Replaced hardcoded `initial_score = 35.0` and ML L2-regularization boilerplate with real calculated per-student concept accuracy (`< 50%` weak concept detection weighted by marks) and chapter-grounded micro-lessons, revision sheets, and 3-question mini-quizzes.
   - **Certificate Timing & Progress Unlock Mismatch (`progress.py`, `quizzes.py`, `StudentCourseView.tsx`):** Extracted `check_and_issue_course_certificate` and invoked it from both `/progress/video` and `/quizzes/{id}/submit`; fixed `StudentCourseView.tsx` reading `progress?.[sec.id]` (instead of undefined `progress?.sections?.[sec.id]`).
   - **Seeded Cross-Domain Quiz Contamination (`seed.py` & `seed_catalog.py`):** Reconciled duplicate seed courses and replaced identical ML questions in `dist-201` and `algo-101` with domain-specific quizzes, plus added `dbms-101`.
   - **Auth, RBAC, Analytics & Uploads (`auth.py`, `deps.py`, `security.py`, `analytics.py`, `teachers.py`, `admin.py`, `integrations.py`, `LoginPage.tsx`, `Header.tsx`, `RegisterPage.tsx`):**
     - Restricted public `/auth/register` strictly to `student` (`403` for elevated roles) and removed the role dropdown from `RegisterPage.tsx`.
     - Added JWT `jti` claims, `RevokedToken` table, `POST /auth/logout` revocation, and HTTP `401` on inactive/revoked tokens.
     - Removed hardcoded evaluator passwords from `Header.tsx` and `LoginPage.tsx`, replacing them with server-gated `/auth/demo-status` and `/auth/demo-login/{role}` governed by `ALLOW_DEMO_AUTOLOGIN`.
     - Scoped `missed_concepts` and `video_engagement` in `/analytics/teacher`, computed real `learning_streak_days` in `/analytics/student`, added live `/analytics/hod`, implemented validated audio/portrait uploads in `teachers.py`, added path sanitization (`os.path.basename`) on `/notes` and `/media`, and wired live AI health into `/integrations/`.

6. **Frontend UX & Mobile Responsiveness Fixes**
   - Upgraded `CourseCreatorPage.tsx`, `CourseBuilderPage.tsx`, `SectionLearningPortal.tsx` (with `AcademicMarkdown.tsx`, video seek/speed/volume/CC/fullscreen/scene-jump + interactive slide mode, quiz navigator/countdown/autosave/confirmation/remediation triggers, and multi-turn persisted chat sessions), `HodDashboard.tsx` (real faculty metrics + inspect modal with `aria-label` and `Escape` close), `TeacherVoiceProfilePage.tsx`, `StudentCatalogPage.tsx` (enrollment badge + pluralization), and responsive mobile drawer (`DashboardLayout.tsx`, `Header.tsx`, `Sidebar.tsx`, `SystemHealthPage.tsx`).

---

## 2. Database & Generated Assets Snapshot

Observed SQLite state in `backend/eduai.db` after non-destructive migrations (`backend/migrations/migrate.py`) and enriched seeding (`backend/app/db/seed.py`):

- **Row Counts:** `users`: `15`, `courses`: `4`, `sections`: `8`, `artifacts`: `48`, `quiz_questions`: `32`, `enrollments`: `20`, `certificates`: `1` (`EDU-DEMO-2026`).
- **Chapter Word Counts Across the 4 Seeded Courses:**
  - `Applied Algorithms & Computational Complexity` — Ch 1: `704` words
  - `Database Management Systems & Indexing` — Ch 1: `755` words; Ch 2: `696` words
  - `Distributed Systems & Cloud Architecture` — Ch 1: `1,215` words; Ch 2: `692` words
  - `Introduction to Machine Learning` — Ch 1: `1,488` words; Ch 2: `1,039` words; Ch 3: `904` words
- **Rendered Multi-Scene MP4 Videos on Disk:** `16` MP4 files (`5.1M–8.9M` main lectures; `1.0M–1.6M` summary briefings) in `storage/media/` alongside `.vtt` caption files and per-scene PNG slides in `storage/media/slides/`.

---

## 3. Executed Test & Verification Summary

| Check / Suite | Scope & Conditions | Latest Observed Outcome |
| :--- | :--- | :--- |
| **Core & Extended Integration Suite** (`AI_PROVIDER=local PYTHONPATH=backend backend/venv/bin/pytest backend/tests/test_eduai.py backend/tests/test_eduai_extended.py -v`) | 17 tests covering auth/RBAC, logout revocation, role restrictions, blank `fill_blank` fix, weighted short-answer grading, adaptive remediation domain grounding, chapter CRUD/reorder, chat persistence, HOD analytics, validated uploads, and multi-scene FFmpeg/ffprobe video pipeline | **17 passed, 0 failed** (`135.98s`) *(note: executed with `AI_PROVIDER=local` deterministic AI mode for CI speed; live Ollama tests below)* |
| **20-Question Live RAG Tutor Evaluation** (`PYTHONPATH=backend backend/venv/bin/python -u backend/tests/test_rag_20_questions.py`) | 20 queries across ML, DBMS, Distributed Systems, Algorithms (definitions, comparisons, step-by-step traces, multi-turn pronoun follow-ups, and out-of-context queries) using live Ollama `llama3.2:latest` + `nomic-embed-text:latest` | **20 / 20 passed** (`1013.46s` total; all 20 returned `retrieval_mode: semantic_hybrid`, `206–526` words, `0` errors) |
| **Live Ollama Single-Chapter Synthesis Check** | `generate_course_outline` + `generate_detailed_chapter` on DBMS Normalization via local `llama3.2:latest` | **Passed** (`1,126` words, `is_fallback: False`, `warning: None`, `243.1s` total; `lessons: 1`) |
| **Multi-Scene Video Render & `ffprobe` Check** | Direct execution of `generate_lesson_video` & `validate_video_file` (`video_generator.py`) | **Passed** (`8` scenes, `133.08s` duration, `2,977,348` bytes, `has_video: True`, `has_audio: True`, `audio_mode: tts`) |
| **Frontend Production Build** (`cd frontend && npm run build`) | Full TypeScript compilation (`tsc -b`) and Vite production bundling (`2,324` modules) after final UI fixes | **Built cleanly (`0` TS errors, `2.96s`)** *(emits a Tailwind/esbuild CSS minifier warning on a regex class token `-: \s;` without affecting output)* |
| **Live Browser E2E Walkthrough (`http://127.0.0.1:5173/`)** | Playwright/Chromium verification across Login/Register/Verify-Cert, Student Portal (Catalog, Ch 1 MP4 playback at `5:24` HTTP 206, Interactive Slide Mode, Notes/Hints, Quiz grading & remediation trigger, live multi-turn Ollama AI Tutor + reload persistence), Teacher Studio + Voice Profile, HOD Inspect Modal (`Escape` close), and Admin Health (`390×844` & `1440×900`) | **Passed** (`0` console errors, `0` HTTP >= 400 errors on final check; minor mobile drawer backdrop `z-index`/header clipping caught at `390×844` was subsequently fixed in `DashboardLayout.tsx` + `Header.tsx` and verified via clean `npm run build`) |

---

## 4. Known Limitations & Operational Notes

1. **Local 3B LLM Inference Latency & Single-Lesson Grouping:** On local CPU/Apple Silicon, `llama3.2:latest` (`3.2B Q4_K_M`) takes ~`40–72s` per detailed RAG answer and ~`4 min` per deep ~`1,100`-word chapter (`180s` per sub-call timeout budget) and sometimes consolidates multiple requested lessons into 1 comprehensive lesson block rather than 3 distinct objects. Configuring `GROQ_API_KEY` (`llama-3.3-70b-versatile`) in `.env` accelerates generation substantially when cloud access is permitted.
2. **TTS & Avatar Synthesis Capabilities:** Video narration uses `gTTS` (falling back gracefully to silent timed tracks via FFmpeg `anullsrc` or browser Web Speech Synthesis in offline environments) paired with Pillow-rendered multi-scene slide diagrams—NOT voice-cloning XTTS-v2 or SadTalker talking-head synthesis. Teacher voice/portrait uploads are validated, stored, and previewable as profile reference media.
3. **Quiz & Mobile Post-Fix Re-Check Scope:** `17/17` backend tests ran after all backend changes cleanly; the final 2-file responsive CSS/layout fix (`DashboardLayout.tsx`, `Header.tsx`) was verified via `tsc -b && vite build` (`npm run build`), while the earlier interactive browser walkthrough verified desktop & core `390×844` stacking prior to that minor header/backdrop tweak.
4. **Live Servers Status:** Both FastAPI (`http://127.0.0.1:8000`) and Vite (`http://127.0.0.1:5173`) daemons remain active from verification (`curl http://127.0.0.1:8000/health` returned `200 ok`).

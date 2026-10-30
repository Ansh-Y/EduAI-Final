# EduAI University Platform — Setup & Execution Guide

## 1. Prerequisites
- **Operating System**: macOS, Linux, or Windows WSL2
- **Python**: 3.11+
- **Node.js**: v18+ or v20+
- **FFmpeg**: v5.0+ installed on system path (used for video and audio rendering)

---

## 2. Quick Start (Zero to Running in 2 Minutes)

### Step A: Clone & Environment Setup
```bash
git clone <repo-url>
cd EduAI-Final
cp .env.example .env
```

### Step B: Backend Virtualenv & Dependencies
```bash
python3.11 -m venv backend/venv
source backend/venv/bin/activate
pip install -r backend/requirements.txt email-validator
```

### Step C: Seed Database & Compile Sample Media
Run the comprehensive seed script to initialize the university database with 1 institution, 3 departments, faculty, students, courses, ReportLab notes, Word documents, and MP4 videos:
```bash
PYTHONPATH=backend python backend/app/db/seed.py
```

### Step D: Launch Backend Server
```bash
PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
The FastAPI Swagger interactive documentation is accessible at: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

### Step E: Launch Frontend Client
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
Open your browser at: [http://localhost:5173](http://localhost:5173)

---

## 3. Pre-Seeded Academic Accounts

| Role | Email Address | Password | Privileges |
| :--- | :--- | :--- | :--- |
| **University Admin** | `admin@eduai.edu` | `admin123` | Institutional branding, departments, user roles, bulk CSV enrollment, system health |
| **Department Head** | `hod.cs@eduai.edu` | `hod123` | Course approval queue, review comments, faculty audit |
| **Teacher (Alan)** | `teacher.alan@eduai.edu` | `teacher123` | AI course generation, script editor, artifact regeneration, analytics |
| **Teacher (Ada)** | `teacher.ada@eduai.edu` | `teacher123` | Distributed systems course management |
| **Student** | `student1@eduai.edu` | `student123` | 5-tab learning portal, video player, quiz, Ask Anything RAG, diploma |
| **Student Cohort** | `student2@eduai.edu` ... `student10@eduai.edu` | `student123` | Simulated cohort for analytics & load testing |

*Tip: The header bar features a one-click role switcher to easily transition between roles during demonstration.*

---

## 4. Configuring Free AI Providers

### Primary Provider: Groq Cloud LLM
1. Obtain a free API key at [https://console.groq.com/keys](https://console.groq.com/keys).
2. Set in `.env`:
   ```env
   AI_PROVIDER=groq
   GROQ_API_KEY=gsk_your_groq_api_key_here
   GROQ_MODEL=llama-3.3-70b-versatile
   ```

### Offline Fallback: Ollama
1. Download Ollama from [https://ollama.ai](https://ollama.ai)
2. Run `ollama pull llama3`
3. Set in `.env`:
   ```env
   AI_PROVIDER=ollama
   OLLAMA_BASE_URL=http://localhost:11434
   ```

*(Note: If no external keys are configured, EduAI includes a built-in deterministic academic curriculum generator so all features remain functional out of the box).*

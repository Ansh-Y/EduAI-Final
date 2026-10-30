# EduAI Deployment & Infrastructure Guide

## 1. Local Development
- **Backend**: FastAPI with Python 3.11 virtualenv
- **Database**: SQLite default (instant zero-friction out-of-the-box dev/testing) or PostgreSQL
- **Frontend**: Vite development server on port 5173

---

## 2. Docker & Containerized Deployment
The repository includes production Dockerfiles and a `docker-compose.yml` orchestrating:
1. `db`: PostgreSQL 15 database container with persistent volume `pgdata`.
2. `redis`: Redis 7 task broker.
3. `backend`: FastAPI Python 3.11 container with FFmpeg, ReportLab, and Uvicorn.
4. `frontend`: Multi-stage build producing static assets served by Nginx on port 80.

### Starting Docker Environment
```bash
docker compose up -d --build
```

---

## 3. Production Hosting Options
- **Backend & Workers**: Railway, Render, Fly.io, or AWS ECS/EC2 with GPU support for high-throughput video generation.
- **Database**: Supabase PostgreSQL or AWS RDS with Row Level Security (RLS) enabled.
- **Storage**: Supabase Storage or Cloudflare R2 for zero-egress video streaming.
- **Frontend**: Vercel, Netlify, or AWS CloudFront/S3.

FROM python:3.11-slim

WORKDIR /app

ENV PYTHONPATH=/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install system dependencies including ffmpeg for multi-scene video synthesis
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Ensure local storage directories exist cleanly inside /app/storage
RUN mkdir -p storage/media/slides storage/media/voices storage/media/portraits storage/uploads storage/certificates storage/notes

EXPOSE 8000

CMD ["sh", "-c", "PYTHONPATH=/app python migrations/migrate.py && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

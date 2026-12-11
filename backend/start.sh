#!/bin/bash
# FrameFlow AI — Start Script
# Starts Redis, Celery worker, and FastAPI server

echo "🎬 FrameFlow AI — Starting services..."
echo ""

# Check Redis
if ! command -v redis-server &> /dev/null; then
    echo "❌ Redis not found. Install: brew install redis"
    exit 1
fi

# Check FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ FFmpeg not found. Install: brew install ffmpeg"
    exit 1
fi

# Copy .env if not exists
if [ ! -f .env ]; then
    cp .env.example .env
    echo "⚠️  Created .env from template. Please set your GEMINI_API_KEY."
fi

# Start Redis in background
echo "🔴 Starting Redis..."
redis-server --daemonize yes --port 6379

# Start Celery worker in background
# --pool=solo prevents fork-related SIGSEGV crashes with OpenCV + moviepy on macOS
echo "🟢 Starting Celery worker (solo pool)..."
celery -A app.core.worker.celery worker --loglevel=info --pool=solo &
CELERY_PID=$!

# Wait for Celery to initialize
sleep 2

# Start FastAPI
echo "🔵 Starting FastAPI server..."
echo ""
echo "   API:  http://localhost:8000"
echo "   Docs: http://localhost:8000/docs"
echo ""
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Cleanup on exit
kill $CELERY_PID 2>/dev/null
redis-cli shutdown 2>/dev/null

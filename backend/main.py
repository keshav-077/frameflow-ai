"""
FrameFlow AI — FastAPI Application Entry Point

FastAPI application entry point with CORS middleware, request logging,
health checks, and WebSocket progress updates via Redis Pub/Sub.
"""
import time
import logging
import os

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.api.upload import router as upload_router
from app.api.analyze import router as analyze_router
from app.api.projects import router as projects_router
from app.api.timeline import router as timeline_router
from app.services.websocket_service import ws_manager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger("main")

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered video editor with Claude timeline generation",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware (from reference repo pattern)
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()

    forwarded_for = request.headers.get("X-Forwarded-For")
    client_ip = forwarded_for.split(",")[0] if forwarded_for else (
        request.client.host if request.client else "unknown"
    )

    logger.info(f"← {request.method} {request.url.path} from {client_ip}")
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"→ {request.method} {request.url.path} — {response.status_code} in {process_time:.3f}s")
    response.headers["X-Process-Time"] = f"{process_time:.4f}"
    return response


# Mount API routers
app.include_router(upload_router, prefix="/api", tags=["Upload"])
app.include_router(analyze_router, prefix="/api", tags=["Analyze"])
app.include_router(projects_router, prefix="/api", tags=["Projects"])
app.include_router(timeline_router, prefix="/api", tags=["Timeline"])


# WebSocket endpoint for real-time progress
@app.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint that subscribes to Redis Pub/Sub for a specific
    task and forwards progress updates to the connected client.
    """
    await ws_manager.connect(websocket, task_id)
    try:
        await ws_manager.subscribe_and_forward(websocket, task_id)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for task {task_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        ws_manager.disconnect(websocket, task_id)


# Health check
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# Root
@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }

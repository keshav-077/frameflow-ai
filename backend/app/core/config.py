from pydantic_settings import BaseSettings
from pathlib import Path
import os

class Settings(BaseSettings):
    """Application settings loaded once at startup."""
    APP_NAME: str = "FrameFlow AI"
    APP_VERSION: str = "1.0.0"

    # Gemini API (primary AI provider)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Whisper transcription
    WHISPER_MODEL: str = "base.en"

    # Smart cropping
    FACE_DETECTION_CONFIDENCE: float = 0.3
    FACE_DETECTION_MIN_NEIGHBORS: int = 8
    SMART_CROP_ENABLED: bool = True
    SUBTITLE_FONT: str = "Franklin-Gothic"
    SUBTITLE_COLOR: str = "#2699ff"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Uploads
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 500

    # Logging
    LOG_LEVEL: str = "INFO"

    # Allowed media types
    ALLOWED_VIDEO_TYPES: list = [
        "video/mp4", "video/quicktime", "video/x-msvideo",
        "video/webm", "video/x-matroska"
    ]
    ALLOWED_IMAGE_TYPES: list = [
        "image/jpeg", "image/png", "image/webp", "image/gif"
    ]
    ALLOWED_AUDIO_TYPES: list = [
        "audio/mpeg", "audio/wav", "audio/ogg", "audio/flac"
    ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

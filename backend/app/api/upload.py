"""
Upload API — accepts multiple media files, creates a project, and returns metadata.
"""
import os
import uuid
import json
import logging
from datetime import datetime
from typing import List

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.core.config import settings
from app.dtos.models import MediaFile, MediaFileType, UploadResponse
from app.constants.status import ProjectStatus

logger = logging.getLogger("upload_api")
router = APIRouter()


def detect_file_type(mime_type: str) -> MediaFileType:
    """Determine file type category from MIME type."""
    if mime_type in settings.ALLOWED_VIDEO_TYPES:
        return MediaFileType.VIDEO
    elif mime_type in settings.ALLOWED_IMAGE_TYPES:
        return MediaFileType.IMAGE
    elif mime_type in settings.ALLOWED_AUDIO_TYPES:
        return MediaFileType.AUDIO
    return None


@router.post("/upload", response_model=UploadResponse)
async def upload_files(files: List[UploadFile] = File(...)):
    """
    Upload multiple media files and create a new project.
    Returns project_id and file metadata.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    # Create project
    project_id = str(uuid.uuid4())[:8]
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    os.makedirs(project_dir, exist_ok=True)

    media_files = []

    for upload_file in files:
        # Validate file type
        file_type = detect_file_type(upload_file.content_type)
        if file_type is None:
            logger.warning(f"Skipping unsupported file type: {upload_file.content_type}")
            continue

        # Generate unique filename
        file_id = str(uuid.uuid4())[:8]
        ext = os.path.splitext(upload_file.filename)[1]
        safe_filename = f"{file_id}{ext}"
        file_path = os.path.join(project_dir, safe_filename)

        # Save file
        content = await upload_file.read()
        file_size = len(content)

        # Check file size
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        if file_size > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File {upload_file.filename} exceeds {settings.MAX_FILE_SIZE_MB}MB limit"
            )

        with open(file_path, "wb") as f:
            f.write(content)

        media_file = MediaFile(
            id=file_id,
            filename=safe_filename,
            original_name=upload_file.filename,
            file_type=file_type,
            mime_type=upload_file.content_type,
            size_bytes=file_size
        )
        media_files.append(media_file)

    if not media_files:
        raise HTTPException(status_code=400, detail="No valid media files provided")

    # Save project metadata
    project_meta = {
        "id": project_id,
        "status": ProjectStatus.QUEUED.value,
        "files": [f.model_dump() for f in media_files],
        "progress": 0,
        "progress_message": "Files uploaded, ready for analysis",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }

    meta_path = os.path.join(project_dir, "project.json")
    with open(meta_path, "w") as f:
        json.dump(project_meta, f, indent=2)

    logger.info(f"Project {project_id} created with {len(media_files)} files")

    return UploadResponse(
        project_id=project_id,
        files=media_files,
        message=f"Successfully uploaded {len(media_files)} files"
    )

"""
Projects API — fetch project metadata and status.
"""
import os
import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.config import settings

logger = logging.getLogger("projects_api")
router = APIRouter()


@router.get("/projects/{project_id}")
async def get_project(project_id: str):
    """Get project metadata and current status."""
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")

    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Project not found")

    with open(meta_path, "r") as f:
        project = json.load(f)

    return project


@router.get("/projects/{project_id}/thumbnail/{file_id}")
async def get_thumbnail(project_id: str, file_id: str):
    """Serve a generated thumbnail image."""
    thumb_path = os.path.join(
        settings.UPLOAD_DIR, project_id, "thumbnails", f"{file_id}.jpg"
    )

    if not os.path.exists(thumb_path):
        raise HTTPException(status_code=404, detail="Thumbnail not found")

    return FileResponse(thumb_path, media_type="image/jpeg")


@router.get("/projects/{project_id}/file/{file_id}")
async def get_file(project_id: str, file_id: str):
    """Serve an uploaded media file for preview."""
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")

    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Project not found")

    with open(meta_path, "r") as f:
        project = json.load(f)

    for file_info in project.get("files", []):
        if file_info["id"] == file_id:
            file_path = os.path.join(project_dir, file_info["filename"])
            if os.path.exists(file_path):
                return FileResponse(file_path, media_type=file_info["mime_type"])

    raise HTTPException(status_code=404, detail="File not found")

"""
Timeline API — retrieve and approve AI-generated timelines.
"""
import os
import json
import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.constants.status import ProjectStatus

logger = logging.getLogger("timeline_api")
router = APIRouter()


@router.get("/timeline/{project_id}")
async def get_timeline(project_id: str):
    """Get the AI-generated timeline for a project."""
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")

    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Project not found")

    with open(meta_path, "r") as f:
        project = json.load(f)

    timeline = project.get("timeline")
    if not timeline:
        raise HTTPException(status_code=404, detail="Timeline not yet generated")

    return timeline


@router.post("/timeline/{project_id}/approve")
async def approve_timeline(project_id: str):
    """Approve the generated timeline."""
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")

    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Project not found")

    with open(meta_path, "r") as f:
        project = json.load(f)

    if not project.get("timeline"):
        raise HTTPException(status_code=400, detail="No timeline to approve")

    project["status"] = ProjectStatus.APPROVED.value
    project["updated_at"] = datetime.utcnow().isoformat()

    with open(meta_path, "w") as f:
        json.dump(project, f, indent=2)

    logger.info(f"Timeline approved for project {project_id}")

    return {"message": "Timeline approved", "project_id": project_id}

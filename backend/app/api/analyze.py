"""
Analyze API — triggers the Celery analysis pipeline for a project.
"""
import os
import json
import logging

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.core.worker import analyze_project_task
from app.dtos.models import AnalyzeResponse

logger = logging.getLogger("analyze_api")
router = APIRouter()


@router.post("/analyze/{project_id}", response_model=AnalyzeResponse)
async def analyze_project(project_id: str):
    """
    Trigger the analysis pipeline for a project.
    Sends the job to Celery and immediately returns the task_id.
    """
    # Verify project exists
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")

    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Project not found")

    with open(meta_path, "r") as f:
        project = json.load(f)

    # Prevent re-analysis if already running
    if project.get("status") in ("analyzing", "extracting_metadata",
                                  "analyzing_audio", "generating_thumbnails",
                                  "generating_timeline"):
        raise HTTPException(status_code=409, detail="Analysis already in progress")

    # Queue the Celery task
    task = analyze_project_task.delay(project_id)

    # Update project with task info
    project["task_id"] = task.id
    project["status"] = "analyzing"
    project["progress"] = 0
    project["progress_message"] = "Analysis queued..."

    with open(meta_path, "w") as f:
        json.dump(project, f, indent=2)

    logger.info(f"Analysis queued for project {project_id}, task {task.id}")

    return AnalyzeResponse(
        task_id=task.id,
        project_id=project_id,
        message="Analysis started"
    )

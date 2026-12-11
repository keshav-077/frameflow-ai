"""
Celery worker — 8-step AI video analysis pipeline.

Pipeline:
  1. Extract media metadata (ffprobe)
  2. Extract audio (ffmpeg)
  3. Audio analysis (librosa BPM + waveform)
  4. Generate thumbnails (ffmpeg)
  5. Transcribe audio (Whisper)
  6. AI highlight selection (GPT-4o-mini / Claude)
  7. Smart crop to 9:16 vertical (OpenCV face + motion)
  8. AI timeline generation (Claude)
"""
import os
import json
import uuid
import logging
from datetime import datetime
from celery import Celery

from app.core.config import settings
from app.constants.status import ProjectStatus
from app.services.media_service import (
    get_media_info, extract_audio, generate_thumbnail, generate_image_thumbnail
)
from app.services.audio_service import analyze_audio
from app.services.ai_service import generate_timeline
from app.services.websocket_service import publish_progress
from app.services.transcription_service import transcribe_audio
from app.services.highlight_service import select_highlight
from app.services.smart_crop_service import crop_to_vertical, crop_video_segment
from app.services.subtitle_service import add_subtitles, generate_srt
from app.dtos.models import (
    MediaFile, MediaFileType, AudioAnalysis,
    TranscriptionResult, HighlightSelection
)

logger = logging.getLogger("celery_worker")

# Celery app configuration
celery = Celery(
    "worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    result_expires=3600,
)


def load_project(project_id: str) -> dict:
    """Load project metadata from JSON file."""
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")
    if os.path.exists(meta_path):
        with open(meta_path, "r") as f:
            return json.load(f)
    return None


def save_project(project_id: str, data: dict):
    """Save project metadata to JSON file."""
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    meta_path = os.path.join(project_dir, "project.json")
    with open(meta_path, "w") as f:
        json.dump(data, f, indent=2, default=str)


@celery.task(bind=True, name="analyze_project")
def analyze_project_task(self, project_id: str):
    """
    Main analysis pipeline — 8 steps from upload to timeline.
    """
    task_id = self.request.id
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)

    try:
        # Load project
        project = load_project(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found")

        project["task_id"] = task_id
        project["status"] = ProjectStatus.ANALYZING.value
        save_project(project_id, project)

        files = project.get("files", [])
        total_steps = 8
        current_step = 0

        # ══════════════════════════════════════════════════════
        # Step 1: Extract media metadata
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.EXTRACTING_METADATA.value,
            int(current_step / total_steps * 100),
            "Extracting media metadata...",
            "metadata"
        )

        for i, file_info in enumerate(files):
            file_path = os.path.join(project_dir, file_info["filename"])
            if os.path.exists(file_path):
                info = get_media_info(file_path)
                if info:
                    files[i]["duration"] = info.get("duration", 0)
                    files[i]["width"] = info.get("width")
                    files[i]["height"] = info.get("height")

        project["files"] = files
        save_project(project_id, project)

        # ══════════════════════════════════════════════════════
        # Step 2: Extract audio from videos
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.ANALYZING_AUDIO.value,
            int(current_step / total_steps * 100),
            "Extracting audio tracks...",
            "audio"
        )

        audio_analysis = None
        audio_path = None

        for file_info in files:
            file_path = os.path.join(project_dir, file_info["filename"])
            if file_info["file_type"] == "audio":
                audio_path = file_path
                break
            elif file_info["file_type"] == "video":
                extracted = os.path.join(project_dir, f"audio_{file_info['id']}.wav")
                result = extract_audio(file_path, extracted)
                if result:
                    audio_path = extracted
                    break

        # ══════════════════════════════════════════════════════
        # Step 3: Audio analysis (librosa BPM + waveform)
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.ANALYZING_AUDIO.value,
            int(current_step / total_steps * 100),
            "Analyzing audio BPM and waveform...",
            "audio"
        )

        if audio_path and os.path.exists(audio_path):
            audio_analysis = analyze_audio(audio_path)
            if audio_analysis:
                project["audio_analysis"] = audio_analysis.model_dump()
                save_project(project_id, project)

        # ══════════════════════════════════════════════════════
        # Step 4: Generate thumbnails
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.GENERATING_THUMBNAILS.value,
            int(current_step / total_steps * 100),
            "Generating thumbnails...",
            "thumbnails"
        )

        thumbs_dir = os.path.join(project_dir, "thumbnails")
        os.makedirs(thumbs_dir, exist_ok=True)

        for i, file_info in enumerate(files):
            file_path = os.path.join(project_dir, file_info["filename"])
            thumb_path = os.path.join(thumbs_dir, f"{file_info['id']}.jpg")

            if file_info["file_type"] == "video":
                ts = min(1.0, file_info.get("duration", 1.0) / 2)
                generate_thumbnail(file_path, thumb_path, timestamp=ts)
            elif file_info["file_type"] == "image":
                generate_image_thumbnail(file_path, thumb_path)

            if os.path.exists(thumb_path):
                files[i]["thumbnail_path"] = f"thumbnails/{file_info['id']}.jpg"

        project["files"] = files
        save_project(project_id, project)

        # ══════════════════════════════════════════════════════
        # Step 5: Transcribe audio (Whisper)
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.TRANSCRIBING.value,
            int(current_step / total_steps * 100),
            "Transcribing audio with Whisper...",
            "transcription"
        )

        transcription = None
        if audio_path and os.path.exists(audio_path):
            transcription = transcribe_audio(audio_path)
            if transcription:
                project["transcription"] = transcription.model_dump()
                save_project(project_id, project)
                logger.info(f"Transcription: {len(transcription.segments)} segments, "
                           f"{len(transcription.full_text)} chars")

        # ══════════════════════════════════════════════════════
        # Step 6: AI highlight selection (GPT-4o-mini / Claude)
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.SELECTING_HIGHLIGHTS.value,
            int(current_step / total_steps * 100),
            "AI selecting best highlight moments...",
            "highlights"
        )

        highlight = None
        if transcription and len(transcription.segments) > 0:
            highlight = select_highlight(transcription)
            if highlight:
                project["highlight"] = highlight.model_dump()
                save_project(project_id, project)
                logger.info(f"Highlight: {highlight.start}s - {highlight.end}s "
                           f"({highlight.duration}s)")

        # ══════════════════════════════════════════════════════
        # Step 7: Smart crop + subtitles
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.SMART_CROPPING.value,
            int(current_step / total_steps * 100),
            "Smart cropping & adding subtitles...",
            "smart_crop"
        )

        smart_crop_result = None
        if settings.SMART_CROP_ENABLED:
            # Find first video file for smart cropping
            for file_info in files:
                if file_info["file_type"] == "video":
                    video_path = os.path.join(project_dir, file_info["filename"])
                    source_for_crop = video_path

                    # If highlight exists, extract that segment first
                    if highlight:
                        segment_path = os.path.join(project_dir,
                                                    f"highlight_{file_info['id']}.mp4")
                        if crop_video_segment(video_path, segment_path,
                                            highlight.start, highlight.end):
                            source_for_crop = segment_path

                    # Smart crop to 9:16
                    cropped_path = os.path.join(project_dir,
                                               f"cropped_{file_info['id']}.mp4")
                    smart_crop_result = crop_to_vertical(source_for_crop, cropped_path)

                    if smart_crop_result:
                        project["smart_crop"] = smart_crop_result.model_dump()

                        # Add subtitles if transcription available
                        if transcription:
                            subtitled_path = os.path.join(
                                project_dir, f"subtitled_{file_info['id']}.mp4"
                            )
                            offset = highlight.start if highlight else 0.0
                            sub_ok = add_subtitles(cropped_path, subtitled_path,
                                                  transcription, offset)

                            if sub_ok:
                                smart_crop_result.output_path = subtitled_path
                                project["smart_crop"]["output_path"] = subtitled_path

                            # Also generate SRT file
                            srt_path = os.path.join(project_dir,
                                                   f"subtitles_{file_info['id']}.srt")
                            generate_srt(transcription, srt_path, offset)

                        save_project(project_id, project)
                    break

        # ══════════════════════════════════════════════════════
        # Step 8: AI Timeline Generation (Claude)
        # ══════════════════════════════════════════════════════
        current_step += 1
        publish_progress(
            task_id, project_id,
            ProjectStatus.GENERATING_TIMELINE.value,
            int(current_step / total_steps * 100),
            "AI generating your timeline...",
            "ai_timeline"
        )

        # Convert file dicts to MediaFile models
        media_files = []
        for f in files:
            media_files.append(MediaFile(
                id=f["id"],
                filename=f["filename"],
                original_name=f["original_name"],
                file_type=MediaFileType(f["file_type"]),
                mime_type=f["mime_type"],
                size_bytes=f["size_bytes"],
                duration=f.get("duration"),
                width=f.get("width"),
                height=f.get("height"),
                thumbnail_path=f.get("thumbnail_path")
            ))

        audio_model = (AudioAnalysis(**project["audio_analysis"])
                       if project.get("audio_analysis") else None)
        timeline = generate_timeline(project_id, media_files, audio_model)

        # ══════════════════════════════════════════════════════
        # Complete
        # ══════════════════════════════════════════════════════
        if timeline:
            timeline_dict = timeline.model_dump()
            # Attach transcription and highlight data to timeline
            if transcription:
                timeline_dict["transcription"] = transcription.model_dump()
            if highlight:
                timeline_dict["highlight"] = highlight.model_dump()
            if smart_crop_result:
                timeline_dict["smart_crop"] = smart_crop_result.model_dump()

            project["timeline"] = timeline_dict
            project["status"] = ProjectStatus.COMPLETED.value
            project["progress"] = 100
            project["progress_message"] = "Analysis complete!"
            save_project(project_id, project)

            publish_progress(
                task_id, project_id,
                "completed", 100,
                "Analysis complete!",
                "complete",
                {"timeline": timeline_dict}
            )
        else:
            # Fallback sequential timeline
            fallback_clips = []
            current_time = 0.0
            for idx, f in enumerate(media_files):
                clip_duration = f.duration if f.duration and f.duration > 0 else 4.0
                fallback_clips.append({
                    "id": f"clip_{idx + 1}",
                    "file_id": f.id,
                    "filename": f.original_name,
                    "track": 0,
                    "start_time": current_time,
                    "end_time": current_time + clip_duration,
                    "duration": clip_duration,
                    "transition_in": "fade_in" if idx == 0 else "crossfade",
                    "transition_out": "fade_out" if idx == len(media_files) - 1 else "crossfade",
                    "transition_duration": 0.5,
                    "effects": [],
                    "label": f.original_name
                })
                current_time += clip_duration

            fallback_timeline = {
                "project_id": project_id,
                "clips": fallback_clips,
                "total_duration": current_time,
                "transitions": [],
                "audio_analysis": project.get("audio_analysis"),
                "transcription": project.get("transcription"),
                "highlight": project.get("highlight"),
                "smart_crop": project.get("smart_crop"),
                "ai_notes": "Fallback timeline — AI API unavailable. Clips arranged sequentially.",
                "created_at": datetime.utcnow().isoformat()
            }

            project["timeline"] = fallback_timeline
            project["status"] = ProjectStatus.COMPLETED.value
            project["progress"] = 100
            project["progress_message"] = "Timeline generated (fallback mode)"
            save_project(project_id, project)

            publish_progress(
                task_id, project_id,
                "completed", 100,
                "Timeline generated (fallback mode)",
                "complete",
                {"timeline": fallback_timeline}
            )

        return {"status": "completed", "project_id": project_id}

    except Exception as e:
        logger.error(f"Error in analyze_project_task: {e}", exc_info=True)

        project = load_project(project_id)
        if project:
            project["status"] = ProjectStatus.FAILED.value
            project["error"] = str(e)
            save_project(project_id, project)

        publish_progress(
            task_id, project_id,
            "failed", 0,
            f"Analysis failed: {str(e)}",
            "error"
        )

        return {"status": "failed", "error": str(e)}

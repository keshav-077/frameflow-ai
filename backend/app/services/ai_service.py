"""
AI service — Google Gemini API integration for intelligent timeline generation.
Sends media metadata + audio analysis to Gemini, receives structured timeline JSON.
"""
import json
import time
import logging
from typing import List, Optional

from app.core.config import settings
from app.dtos.models import (
    MediaFile, AudioAnalysis, TimelineResponse,
    TimelineClip, TransitionType
)

logger = logging.getLogger("ai_service")


def generate_timeline(
    project_id: str,
    files: List[MediaFile],
    audio_analysis: Optional[AudioAnalysis] = None
) -> Optional[TimelineResponse]:
    """
    Send media metadata and audio analysis to Gemini API.
    Returns a structured timeline with transitions and timestamps.
    """
    try:
        import google.generativeai as genai

        if not settings.GEMINI_API_KEY:
            logger.warning("No GEMINI_API_KEY configured, skipping AI timeline")
            return None

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(settings.GEMINI_MODEL)

        # Build the media context description
        media_descriptions = []
        for f in files:
            desc = f"- File: '{f.original_name}' (type: {f.file_type.value}, "
            if f.duration:
                desc += f"duration: {f.duration:.1f}s, "
            if f.width and f.height:
                desc += f"resolution: {f.width}x{f.height}, "
            desc += f"size: {f.size_bytes} bytes, id: {f.id})"
            media_descriptions.append(desc)

        media_context = "\n".join(media_descriptions)

        # Audio context
        audio_context = "No audio analysis available."
        if audio_analysis and audio_analysis.bpm > 0:
            audio_context = f"""Audio Analysis:
- BPM: {audio_analysis.bpm}
- Duration: {audio_analysis.duration:.1f}s
- Number of beats detected: {len(audio_analysis.beat_times)}
- Beat times (first 20): {audio_analysis.beat_times[:20]}"""

        prompt = f"""You are an expert video editor AI. Given the following media files and audio analysis, 
generate an optimal video editing timeline. Arrange the clips in a visually compelling order with 
appropriate transitions that sync with the audio beats when possible.

MEDIA FILES:
{media_context}

{audio_context}

Generate a JSON timeline with this exact structure:
{{
    "clips": [
        {{
            "id": "clip_1",
            "file_id": "<matching file id>",
            "filename": "<original filename>",
            "track": 0,
            "start_time": 0.0,
            "end_time": 5.0,
            "duration": 5.0,
            "transition_in": "fade_in",
            "transition_out": "crossfade",
            "transition_duration": 0.5,
            "effects": [],
            "label": "Opening shot"
        }}
    ],
    "total_duration": 30.0,
    "transitions": [
        {{
            "from_clip": "clip_1",
            "to_clip": "clip_2",
            "type": "crossfade",
            "duration": 0.5,
            "at_time": 4.5
        }}
    ],
    "ai_notes": "Brief description of the editing approach"
}}

Rules:
1. Use ALL provided media files in the timeline
2. For videos, respect their actual duration
3. For images, assign 3-5 seconds display time
4. Sync transitions to beat times when BPM data is available
5. Use varied transitions: cut, crossfade, fade_in, fade_out, dissolve, wipe, zoom, slide
6. Start with fade_in, end with fade_out
7. Keep total timeline cohesive and professionally paced
8. Valid transition types: cut, crossfade, fade_in, fade_out, dissolve, wipe, zoom, slide

Return ONLY valid JSON, no markdown code blocks or extra text."""

        logger.info("Sending request to Gemini API for timeline generation...")

        # Retry with backoff for rate limits
        response = None
        for attempt in range(3):
            try:
                response = model.generate_content(prompt)
                break
            except Exception as e:
                if '429' in str(e) and attempt < 2:
                    wait = 15 * (attempt + 1)
                    logger.warning(f"Rate limited, retrying in {wait}s (attempt {attempt+1}/3)")
                    time.sleep(wait)
                else:
                    raise

        if not response:
            logger.error("All Gemini retries exhausted")
            return None

        response_text = response.text.strip()

        # Clean up potential markdown wrapping
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            # Remove first line (```json) and last line (```)
            response_text = "\n".join(lines[1:-1])

        timeline_data = json.loads(response_text)

        # Parse clips
        clips = []
        for clip_data in timeline_data.get("clips", []):
            transition_in = clip_data.get("transition_in")
            transition_out = clip_data.get("transition_out")

            # Validate transition types
            try:
                transition_in = TransitionType(transition_in) if transition_in else None
            except ValueError:
                transition_in = None
            try:
                transition_out = TransitionType(transition_out) if transition_out else None
            except ValueError:
                transition_out = None

            clips.append(TimelineClip(
                id=clip_data.get("id", ""),
                file_id=clip_data.get("file_id", ""),
                filename=clip_data.get("filename", ""),
                track=clip_data.get("track", 0),
                start_time=clip_data.get("start_time", 0),
                end_time=clip_data.get("end_time", 0),
                duration=clip_data.get("duration", 0),
                transition_in=transition_in,
                transition_out=transition_out,
                transition_duration=clip_data.get("transition_duration", 0.5),
                effects=clip_data.get("effects", []),
                label=clip_data.get("label", "")
            ))

        timeline = TimelineResponse(
            project_id=project_id,
            clips=clips,
            total_duration=timeline_data.get("total_duration", 0),
            transitions=timeline_data.get("transitions", []),
            audio_analysis=audio_analysis,
            ai_notes=timeline_data.get("ai_notes", ""),
            created_at=""
        )

        logger.info(f"Timeline generated: {len(clips)} clips, {timeline.total_duration:.1f}s total")
        return timeline

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini response as JSON: {e}")
        return None
    except Exception as e:
        logger.error(f"Error generating timeline via Gemini: {e}")
        return None

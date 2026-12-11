"""
Highlight selection service — uses Google Gemini to find the most engaging
segment from a video transcription.
"""
import json
import time
import logging
from typing import Optional

from app.core.config import settings
from app.dtos.models import HighlightSelection, TranscriptionResult
from app.services.transcription_service import format_transcription_for_llm

logger = logging.getLogger("highlight_service")


def select_highlight(transcription: TranscriptionResult) -> Optional[HighlightSelection]:
    """
    Use Gemini to select the best 2-minute highlight from a transcription.
    """
    if not settings.GEMINI_API_KEY:
        logger.warning("No GEMINI_API_KEY configured, skipping highlight selection")
        return None

    try:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(settings.GEMINI_MODEL)

        formatted_text = format_transcription_for_llm(transcription)

        prompt = f"""You are a video editor AI. Analyze this timestamped video transcription and select 
the most engaging 2-minute segment that contains something interesting, useful, surprising, 
controversial, or thought-provoking.

RULES:
- The selected text should contain only complete sentences
- Do not cut sentences in the middle
- The selected text should form a complete thought
- Pick the segment that would make the best short video clip

Return ONLY a JSON object with this exact structure (no markdown, no extra text):
{{
    "start": <start time in seconds as a number>,
    "end": <end time in seconds as a number>,
    "content": "<the transcribed text from the selected segment, clean text only, NO timestamps>"
}}

TRANSCRIPTION:
{formatted_text}"""

        logger.info("Calling Gemini for highlight selection...")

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
            logger.error("All Gemini retries exhausted for highlights")
            return None

        response_text = response.text.strip()

        # Clean markdown wrapping if present
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            response_text = "\n".join(lines[1:-1])

        data = json.loads(response_text)

        start = float(data["start"])
        end = float(data["end"])

        if start < 0 or end < 0 or end <= start:
            logger.error(f"Invalid time range from Gemini: {start}s - {end}s")
            return None

        highlight = HighlightSelection(
            start=start,
            end=end,
            content=data.get("content", ""),
            duration=end - start
        )

        logger.info(f"Highlight selected: {start}s - {end}s ({end - start:.0f}s duration)")
        return highlight

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini highlight response: {e}")
        return None
    except Exception as e:
        logger.error(f"Highlight selection error: {e}", exc_info=True)
        return None

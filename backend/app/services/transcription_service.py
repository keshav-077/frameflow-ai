"""
Transcription service — GPU-accelerated speech-to-text using faster-whisper.
"""
import logging
from typing import List, Optional

from app.core.config import settings
from app.dtos.models import TranscriptionResult, TranscriptionSegment

logger = logging.getLogger("transcription_service")


def transcribe_audio(audio_path: str) -> Optional[TranscriptionResult]:
    """
    Transcribe audio file using faster-whisper.
    Falls back to CPU if CUDA is unavailable.
    Returns structured TranscriptionResult with segments.
    """
    try:
        from faster_whisper import WhisperModel

        # Detect device
        device = "cpu"
        compute_type = "int8"
        try:
            import torch
            if torch.cuda.is_available():
                device = "cuda"
                compute_type = "float16"
                logger.info("Using CUDA for Whisper transcription")
            else:
                logger.info("CUDA not available, using CPU for Whisper")
        except ImportError:
            logger.info("PyTorch not installed, using CPU for Whisper")

        logger.info(f"Loading Whisper model: {settings.WHISPER_MODEL} on {device}")
        model = WhisperModel(
            settings.WHISPER_MODEL,
            device=device,
            compute_type=compute_type
        )

        logger.info(f"Transcribing: {audio_path}")
        segments_iter, info = model.transcribe(
            audio=audio_path,
            beam_size=5,
            language="en",
            max_new_tokens=128,
            condition_on_previous_text=False
        )

        segments_list = list(segments_iter)

        # Build structured result
        transcription_segments = []
        full_text_parts = []

        for seg in segments_list:
            transcription_segments.append(TranscriptionSegment(
                text=seg.text.strip(),
                start=round(seg.start, 2),
                end=round(seg.end, 2)
            ))
            full_text_parts.append(seg.text.strip())

        result = TranscriptionResult(
            segments=transcription_segments,
            full_text=" ".join(full_text_parts),
            language=info.language if hasattr(info, 'language') else "en",
            duration=info.duration if hasattr(info, 'duration') else 0.0
        )

        logger.info(f"Transcription complete: {len(transcription_segments)} segments, "
                     f"{len(result.full_text)} chars")
        return result

    except ImportError:
        logger.warning("faster-whisper not installed, skipping transcription")
        return None
    except Exception as e:
        logger.error(f"Transcription error: {e}", exc_info=True)
        return None


def format_transcription_for_llm(result: TranscriptionResult) -> str:
    """
    Format transcription segments as timestamped text for LLM input.
    """
    lines = []
    for seg in result.segments:
        lines.append(f"{seg.start} - {seg.end}: {seg.text}")
    return "\n".join(lines)

"""
Subtitle service — burns styled captions into video using MoviePy.

Features:
  - Dynamic font sizing proportional to video height
  - Styled captions with configurable font, color, and outline
  - Time-aligned segments from Whisper transcription
"""
import os
import logging
from typing import List, Tuple, Optional

from app.core.config import settings
from app.dtos.models import TranscriptionResult

logger = logging.getLogger("subtitle_service")


def add_subtitles(
    input_video: str,
    output_video: str,
    transcription: TranscriptionResult,
    video_start_time: float = 0.0
) -> bool:
    """
    Burn subtitles into a video based on transcription segments.

    Args:
        input_video: Path to input video file
        output_video: Path to output video file
        transcription: TranscriptionResult with segments
        video_start_time: Time offset if video was cropped from a longer source
    """
    try:
        from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip
    except ImportError:
        logger.warning("moviepy not installed, skipping subtitles")
        return False

    try:
        video = VideoFileClip(input_video)
        video_duration = video.duration

        # Filter segments to video timeframe
        relevant = []
        for seg in transcription.segments:
            adjusted_start = seg.start - video_start_time
            adjusted_end = seg.end - video_start_time

            if adjusted_end > 0 and adjusted_start < video_duration:
                adjusted_start = max(0, adjusted_start)
                adjusted_end = min(video_duration, adjusted_end)
                relevant.append((seg.text.strip(), adjusted_start, adjusted_end))

        if not relevant:
            logger.info("No transcription segments in video timeframe, copying without subtitles")
            video.write_videofile(output_video, codec='libx264', audio_codec='aac')
            video.close()
            return True

        # Create text clips
        text_clips = []

        # Dynamic font size: ~6.5% of video height (from reference)
        # 1080p → 70px, 720p → 47px
        dynamic_fontsize = int(video.h * 0.065)

        for text, start, end in relevant:
            if not text:
                continue

            try:
                txt_clip = TextClip(
                    text,
                    fontsize=dynamic_fontsize,
                    color=settings.SUBTITLE_COLOR,
                    stroke_color='black',
                    stroke_width=2,
                    font=settings.SUBTITLE_FONT,
                    method='caption',
                    size=(video.w - 100, None)  # 50px margin each side
                )

                # Position at bottom center
                txt_clip = txt_clip.set_position(('center', video.h - txt_clip.h - 100))
                txt_clip = txt_clip.set_start(start)
                txt_clip = txt_clip.set_duration(end - start)

                text_clips.append(txt_clip)
            except Exception as e:
                # Font may not be available — fall back to default
                logger.warning(f"TextClip creation failed for segment, trying fallback font: {e}")
                try:
                    txt_clip = TextClip(
                        text,
                        fontsize=dynamic_fontsize,
                        color=settings.SUBTITLE_COLOR,
                        stroke_color='black',
                        stroke_width=2,
                        method='caption',
                        size=(video.w - 100, None)
                    )
                    txt_clip = txt_clip.set_position(('center', video.h - txt_clip.h - 100))
                    txt_clip = txt_clip.set_start(start)
                    txt_clip = txt_clip.set_duration(end - start)
                    text_clips.append(txt_clip)
                except Exception:
                    logger.warning(f"Skipping subtitle segment: '{text[:50]}...'")
                    continue

        if not text_clips:
            logger.warning("No text clips could be created, copying video without subtitles")
            video.write_videofile(output_video, codec='libx264', audio_codec='aac')
            video.close()
            return True

        logger.info(f"Adding {len(text_clips)} subtitle segments to video...")
        final_video = CompositeVideoClip([video] + text_clips)

        final_video.write_videofile(
            output_video,
            codec='libx264',
            audio_codec='aac',
            fps=video.fps,
            preset='medium',
            bitrate='3000k'
        )

        video.close()
        final_video.close()
        logger.info(f"✓ Subtitles burned → {output_video}")
        return True

    except Exception as e:
        logger.error(f"Subtitle rendering error: {e}", exc_info=True)
        return False


def generate_srt(
    transcription: TranscriptionResult,
    output_path: str,
    video_start_time: float = 0.0
) -> bool:
    """
    Generate an SRT subtitle file from transcription.
    Useful for export alongside the video.
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, seg in enumerate(transcription.segments, 1):
                start = seg.start - video_start_time
                end = seg.end - video_start_time
                if start < 0:
                    start = 0

                f.write(f"{i}\n")
                f.write(f"{_format_srt_time(start)} --> {_format_srt_time(end)}\n")
                f.write(f"{seg.text.strip()}\n\n")

        logger.info(f"SRT file generated: {output_path}")
        return True

    except Exception as e:
        logger.error(f"SRT generation error: {e}")
        return False


def _format_srt_time(seconds: float) -> str:
    """Format seconds to SRT time format: HH:MM:SS,mmm"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

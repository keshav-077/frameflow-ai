"""
Media processing service — FFmpeg operations for thumbnail extraction,
audio track extraction, and media info probing.
"""
import subprocess
import json
import os
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("media_service")


def get_media_info(file_path: str) -> Dict[str, Any]:
    """
    Use ffprobe to extract media metadata: duration, resolution, codec, etc.
    """
    try:
        cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format", "-show_streams",
            file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            logger.error(f"ffprobe error: {result.stderr}")
            return {}

        data = json.loads(result.stdout)
        info = {
            "duration": float(data.get("format", {}).get("duration", 0)),
            "size": int(data.get("format", {}).get("size", 0)),
            "format": data.get("format", {}).get("format_name", ""),
        }

        # Extract video stream info
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                info["width"] = int(stream.get("width", 0))
                info["height"] = int(stream.get("height", 0))
                info["video_codec"] = stream.get("codec_name", "")
                info["fps"] = eval(stream.get("r_frame_rate", "0/1")) if "/" in str(stream.get("r_frame_rate", "0")) else float(stream.get("r_frame_rate", 0))
            elif stream.get("codec_type") == "audio":
                info["audio_codec"] = stream.get("codec_name", "")
                info["sample_rate"] = int(stream.get("sample_rate", 0))
                info["channels"] = int(stream.get("channels", 0))
                info["has_audio"] = True

        return info
    except Exception as e:
        logger.error(f"Error getting media info: {e}")
        return {}


def extract_audio(video_path: str, output_path: str) -> Optional[str]:
    """
    Extract audio track from a video file as WAV for librosa analysis.
    """
    try:
        cmd = [
            "ffmpeg", "-y", "-i", video_path,
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "22050", "-ac", "1",
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            logger.error(f"FFmpeg audio extraction error: {result.stderr}")
            return None
        return output_path
    except Exception as e:
        logger.error(f"Error extracting audio: {e}")
        return None


def generate_thumbnail(video_path: str, output_path: str, timestamp: float = 1.0) -> Optional[str]:
    """
    Generate a thumbnail from a video at the given timestamp.
    """
    try:
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(timestamp),
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            "-vf", "scale=320:-1",
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            logger.error(f"FFmpeg thumbnail error: {result.stderr}")
            return None
        return output_path
    except Exception as e:
        logger.error(f"Error generating thumbnail: {e}")
        return None


def generate_image_thumbnail(image_path: str, output_path: str) -> Optional[str]:
    """
    Generate a resized thumbnail from an image file.
    """
    try:
        from PIL import Image
        img = Image.open(image_path)
        img.thumbnail((320, 320))
        img.save(output_path, "JPEG", quality=85)
        return output_path
    except Exception as e:
        logger.error(f"Error generating image thumbnail: {e}")
        return None

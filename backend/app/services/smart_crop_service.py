"""
Smart cropping service — OpenCV face detection + optical flow motion tracking
for automatic 9:16 vertical video cropping.

Two modes:
  1. Face detected → static face-centered crop (no jitter)
  2. No face (screen recording) → half-width motion tracking with smoothing
"""
import os
import logging
import subprocess
import platform
from typing import Optional

from app.core.config import settings
from app.dtos.models import SmartCropResult

logger = logging.getLogger("smart_crop_service")


def crop_to_vertical(input_video_path: str, output_video_path: str) -> Optional[SmartCropResult]:
    """
    Crop video to vertical 9:16 format with smart face/motion detection.
    """
    try:
        import cv2
        import numpy as np
    except ImportError:
        logger.warning("opencv-python not installed, skipping smart crop")
        return None

    try:
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )

        cap = cv2.VideoCapture(input_video_path, cv2.CAP_FFMPEG)
        if not cap.isOpened():
            logger.error(f"Could not open video: {input_video_path}")
            return None

        original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # Calculate 9:16 dimensions
        vertical_height = int(original_height)
        vertical_width = int(vertical_height * 9 / 16)
        # Ensure even dimensions (required by codecs)
        vertical_width = vertical_width - (vertical_width % 2)
        vertical_height = vertical_height - (vertical_height % 2)

        logger.info(f"Smart crop: {original_width}x{original_height} → {vertical_width}x{vertical_height}")

        if original_width < vertical_width:
            logger.error("Original video width is less than needed vertical width")
            cap.release()
            return None

        # ── Face detection in first 30 frames ──
        logger.info("Detecting faces in first 30 frames...")
        face_positions = []
        for i in range(min(30, total_frames)):
            ret, frame = cap.read()
            if not ret:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=settings.FACE_DETECTION_MIN_NEIGHBORS,
                minSize=(30, 30)
            )
            if len(faces) > 0:
                # Get largest face
                best_face = max(faces, key=lambda f: f[2] * f[3])
                x, y, w, h = best_face
                face_center_x = x + w // 2
                face_positions.append(face_center_x)

        # Determine crop mode
        if face_positions:
            # Face mode: static crop centered on median face position
            avg_face_x = int(sorted(face_positions)[len(face_positions) // 2])
            avg_face_x += 60  # Slight right offset (from reference)
            x_start = max(0, min(avg_face_x - vertical_width // 2,
                                 original_width - vertical_width))
            use_motion_tracking = False
            crop_mode = "face_centered"
            logger.info(f"✓ Face detected ({len(face_positions)} detections). "
                       f"Static crop at x={x_start}")
        else:
            # Screen recording mode: motion tracking
            use_motion_tracking = True
            x_start = 0
            crop_mode = "motion_tracking"
            logger.info("✗ No face detected. Using motion tracking mode")

        # Reset to beginning
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        # Scale factor for screen recording mode
        if use_motion_tracking:
            target_display_width = original_width * 0.67
            scale = vertical_width / target_display_width
            scaled_width = int(original_width * scale)
            scaled_height = int(original_height * scale)

            if scaled_height > vertical_height:
                scale = vertical_height / original_height
                scaled_width = int(original_width * scale)
                scaled_height = int(original_height * scale)

            logger.info(f"Scaling: {original_width}x{original_height} → "
                       f"{scaled_width}x{scaled_height}")

        # Writer setup
        if platform.system() == 'Windows':
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
        else:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')

        out = cv2.VideoWriter(output_video_path, fourcc, fps,
                              (vertical_width, vertical_height))

        frame_count = 0
        smoothed_x = 0
        prev_gray = None
        update_interval = int(fps) if use_motion_tracking else 1

        # ── Process all frames ──
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if use_motion_tracking:
                resized_frame = cv2.resize(frame, (scaled_width, scaled_height),
                                          interpolation=cv2.INTER_LANCZOS4)

                # Update motion tracking once per second
                if frame_count % update_interval == 0:
                    curr_gray = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2GRAY)

                    if prev_gray is not None:
                        flow = cv2.calcOpticalFlowFarneback(
                            prev_gray, curr_gray, None,
                            0.5, 3, 15, 3, 5, 1.2, 0
                        )
                        magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)

                        motion_threshold = 2.0
                        significant_motion = magnitude > motion_threshold

                        if np.any(significant_motion):
                            col_motion = np.sum(magnitude * significant_motion, axis=0)

                            if np.sum(col_motion) > 0:
                                motion_x = int(np.average(
                                    np.arange(scaled_width),
                                    weights=col_motion
                                ))
                                target_x = max(0, min(
                                    motion_x - vertical_width // 2,
                                    scaled_width - vertical_width
                                ))
                                # 90/10 smoothing (from reference)
                                smoothed_x = int(0.90 * smoothed_x + 0.10 * target_x)

                    prev_gray = curr_gray

                # Crop from scaled frame
                crop_x_start = int(smoothed_x)
                crop_x_end = min(crop_x_start + vertical_width, scaled_width)

                if crop_x_end - crop_x_start < vertical_width:
                    crop_x_start = max(0, crop_x_end - vertical_width)

                cropped_frame = resized_frame[:, crop_x_start:crop_x_end]

                # Letterboxing if needed
                if scaled_height < vertical_height:
                    canvas = np.zeros((vertical_height, vertical_width, 3), dtype=np.uint8)
                    offset_y = (vertical_height - scaled_height) // 2
                    canvas[offset_y:offset_y + scaled_height, :] = cropped_frame
                    cropped_frame = canvas
                elif scaled_height > vertical_height:
                    cropped_frame = cropped_frame[:vertical_height, :]
            else:
                # Face mode: static crop
                cropped_frame = frame[:, x_start:x_start + vertical_width]

            if cropped_frame.shape[1] == 0:
                logger.warning(f"Empty crop at frame {frame_count}")
                break

            # Ensure dimensions match
            if (cropped_frame.shape[0] != vertical_height or
                    cropped_frame.shape[1] != vertical_width):
                cropped_frame = cv2.resize(cropped_frame,
                                          (vertical_width, vertical_height),
                                          interpolation=cv2.INTER_LANCZOS4)

            out.write(cropped_frame)
            frame_count += 1

            if frame_count % 200 == 0:
                logger.info(f"Smart crop progress: {frame_count}/{total_frames} frames")

        cap.release()
        out.release()

        logger.info(f"Smart crop complete: {frame_count} frames → {output_video_path}")

        return SmartCropResult(
            output_path=output_video_path,
            crop_mode=crop_mode,
            face_detected=len(face_positions) > 0,
            face_position_x=avg_face_x if face_positions else None,
            output_width=vertical_width,
            output_height=vertical_height
        )

    except Exception as e:
        logger.error(f"Smart crop error: {e}", exc_info=True)
        return None


def crop_video_segment(input_path: str, output_path: str,
                       start_time: float, end_time: float) -> bool:
    """
    Extract a time segment from a video using FFmpeg.
    """
    try:
        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-ss", str(start_time),
            "-to", str(end_time),
            "-c:v", "libx264",
            "-c:a", "aac",
            "-preset", "medium",
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode == 0 and os.path.exists(output_path):
            logger.info(f"Segment extracted: {start_time}s-{end_time}s → {output_path}")
            return True
        else:
            logger.error(f"FFmpeg segment extraction failed: {result.stderr[:500]}")
            return False

    except Exception as e:
        logger.error(f"Video segment extraction error: {e}")
        return False


def combine_video_audio(video_path: str, audio_source_path: str,
                        output_path: str, fps: float = 30.0) -> bool:
    """
    Combine a video (with or without audio) with audio from another source.
    """
    try:
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", audio_source_path,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            "-preset", "medium",
            "-b:v", "3000k",
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode == 0 and os.path.exists(output_path):
            logger.info(f"Video + audio combined → {output_path}")
            return True
        else:
            logger.error(f"FFmpeg combine failed: {result.stderr[:500]}")
            return False

    except Exception as e:
        logger.error(f"Video/audio combine error: {e}")
        return False

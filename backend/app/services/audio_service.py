"""
Audio analysis service — librosa-based BPM detection and waveform extraction.
"""
import logging
import numpy as np
from typing import Optional

from app.dtos.models import AudioAnalysis

logger = logging.getLogger("audio_service")


def analyze_audio(audio_path: str) -> Optional[AudioAnalysis]:
    """
    Analyze an audio file using librosa:
    - Detect BPM (tempo)
    - Extract beat times
    - Generate downsampled waveform for visualization
    """
    try:
        import librosa

        logger.info(f"Loading audio file: {audio_path}")
        y, sr = librosa.load(audio_path, sr=22050, mono=True)
        duration = librosa.get_duration(y=y, sr=sr)

        logger.info(f"Audio loaded: {duration:.2f}s, sr={sr}")

        # Detect BPM and beat positions
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        bpm = float(tempo) if not hasattr(tempo, '__len__') else float(tempo[0])
        beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

        logger.info(f"BPM detected: {bpm:.1f}, beats: {len(beat_times)}")

        # Generate downsampled waveform for frontend visualization
        # Downsample to ~500 points for smooth rendering
        target_points = 500
        hop = max(1, len(y) // target_points)
        waveform_raw = np.abs(y[::hop])

        # Normalize to 0-1 range
        max_val = np.max(waveform_raw)
        if max_val > 0:
            waveform_raw = waveform_raw / max_val

        waveform = waveform_raw.tolist()[:target_points]

        return AudioAnalysis(
            bpm=round(bpm, 1),
            beat_times=[round(t, 3) for t in beat_times],
            waveform=[round(w, 4) for w in waveform],
            duration=round(duration, 3),
            sample_rate=sr
        )
    except Exception as e:
        logger.error(f"Error analyzing audio: {e}")
        return None

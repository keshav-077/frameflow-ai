from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class MediaFileType(str, Enum):
    VIDEO = "video"
    IMAGE = "image"
    AUDIO = "audio"


class MediaFile(BaseModel):
    id: str
    filename: str
    original_name: str
    file_type: MediaFileType
    mime_type: str
    size_bytes: int
    duration: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    thumbnail_path: Optional[str] = None


class AudioAnalysis(BaseModel):
    bpm: float = 0.0
    beat_times: List[float] = []
    waveform: List[float] = []
    duration: float = 0.0
    sample_rate: int = 22050


class TranscriptionSegment(BaseModel):
    """A single transcription segment from Whisper."""
    text: str
    start: float
    end: float


class TranscriptionResult(BaseModel):
    """Full transcription result with segments and metadata."""
    segments: List[TranscriptionSegment] = []
    full_text: str = ""
    language: str = "en"
    duration: float = 0.0


class HighlightSelection(BaseModel):
    """AI-selected highlight segment from GPT-4o-mini."""
    start: float = Field(description="Start time of the highlight in seconds")
    end: float = Field(description="End time of the highlight in seconds")
    content: str = Field(default="", description="Transcribed text of the selected highlight")
    duration: float = 0.0


class SmartCropResult(BaseModel):
    """Result from the smart face/motion crop pipeline."""
    output_path: str = ""
    crop_mode: str = ""  # "face_centered" or "motion_tracking"
    face_detected: bool = False
    face_position_x: Optional[int] = None
    output_width: int = 0
    output_height: int = 0


class TransitionType(str, Enum):
    CUT = "cut"
    CROSSFADE = "crossfade"
    FADE_IN = "fade_in"
    FADE_OUT = "fade_out"
    DISSOLVE = "dissolve"
    WIPE = "wipe"
    ZOOM = "zoom"
    SLIDE = "slide"


class TimelineClip(BaseModel):
    id: str
    file_id: str
    filename: str
    track: int = 0
    start_time: float
    end_time: float
    duration: float
    transition_in: Optional[TransitionType] = None
    transition_out: Optional[TransitionType] = None
    transition_duration: float = 0.5
    effects: List[str] = []
    label: Optional[str] = None


class TimelineResponse(BaseModel):
    project_id: str
    clips: List[TimelineClip] = []
    total_duration: float = 0.0
    transitions: List[Dict[str, Any]] = []
    audio_analysis: Optional[AudioAnalysis] = None
    transcription: Optional[TranscriptionResult] = None
    highlight: Optional[HighlightSelection] = None
    smart_crop: Optional[SmartCropResult] = None
    ai_notes: str = ""
    created_at: str = ""


class ProjectMetadata(BaseModel):
    id: str
    status: str = "created"
    files: List[MediaFile] = []
    task_id: Optional[str] = None
    timeline: Optional[TimelineResponse] = None
    audio_analysis: Optional[AudioAnalysis] = None
    transcription: Optional[TranscriptionResult] = None
    highlight: Optional[HighlightSelection] = None
    smart_crop: Optional[SmartCropResult] = None
    progress: int = 0
    progress_message: str = ""
    created_at: str = ""
    updated_at: str = ""
    error: Optional[str] = None


class UploadResponse(BaseModel):
    project_id: str
    files: List[MediaFile]
    message: str


class AnalyzeResponse(BaseModel):
    task_id: str
    project_id: str
    message: str


class ProgressUpdate(BaseModel):
    task_id: str
    project_id: str
    status: str
    progress: int
    message: str
    stage: str = ""
    data: Optional[Dict[str, Any]] = None

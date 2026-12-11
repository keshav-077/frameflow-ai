from enum import Enum

class ProjectStatus(str, Enum):
    CREATED = "created"
    UPLOADING = "uploading"
    QUEUED = "queued"
    ANALYZING = "analyzing"
    EXTRACTING_METADATA = "extracting_metadata"
    ANALYZING_AUDIO = "analyzing_audio"
    GENERATING_THUMBNAILS = "generating_thumbnails"
    TRANSCRIBING = "transcribing"
    SELECTING_HIGHLIGHTS = "selecting_highlights"
    SMART_CROPPING = "smart_cropping"
    ADDING_SUBTITLES = "adding_subtitles"
    GENERATING_TIMELINE = "generating_timeline"
    COMPLETED = "completed"
    FAILED = "failed"
    APPROVED = "approved"

# Project Documentation

## Table of contents

- [46. FrameFlow AI](#46-frameflow-ai)
  - [1. What it is](#1-what-it-is)
  - [2. Problem it solves](#2-problem-it-solves)
  - [3. Impact](#3-impact)
  - [4. System design](#4-system-design)
  - [5. Architecture (detailed, step by step)](#5-architecture-detailed-step-by-step)
  - [6. Models used](#6-models-used)
  - [7. Technologies used](#7-technologies-used)
  - [8. Results](#8-results)
  - [9. Impact of the results](#9-impact-of-the-results)
  - [10. Gaps & unverified claims](#10-gaps--unverified-claims)

---

## 46. FrameFlow AI

### 1. What it is

FrameFlow AI is a browser application and Python backend for uploading video, audio, and image files, analyzing media, and presenting transcription, a selected highlight, crop metadata, audio information, and a proposed clip timeline. The React frontend calls a FastAPI API; a Celery worker performs media processing asynchronously and reports progress through Redis to a WebSocket connection. The implementation creates timeline metadata and a cropped/subtitled video artifact in some paths; it does not implement a general-purpose rendered timeline export or a creator-profile/recommendation system.

### 2. Problem it solves

The code describes an AI-assisted video editing workflow. `backend/app/core/worker.py` sequences metadata extraction, audio analysis, transcription, highlight selection, portrait cropping, subtitles, and timeline generation; the UI presents those outputs for review and timeline approval. The code supports the inference that it aims to reduce manual preparation of short-form edits, but it contains no user research or explicit requirements document identifying a target user or measuring that problem.

### 3. Impact

- **Demonstrated impact:** The repository contains an implemented upload-to-analysis workflow, REST endpoints, a Celery task, progress messages, and a health endpoint. There are no saved production usage figures, benchmark reports, or user outcome measurements.
- **Potential impact (inferred):** Combining transcription, highlight selection, reframing, captions, and timeline suggestions could reduce manual editing steps for short-form video workflows. This is a potential use, not a measured time saving or quality improvement.

### 4. System design

```mermaid
flowchart LR
    B[Browser: React + Vite] -->|upload, read project, timeline| A[FastAPI REST API]
    B <-->|task progress| A
    A -->|enqueue task| R[(Redis)]
    W[Celery worker] -->|consume task| R
    A --> F[(Shared uploads volume)]
    W --> F
    W -->|publish progress| R
    W --> M[FFmpeg / ffprobe / librosa / faster-whisper / OpenCV / MoviePy]
    W --> G[Google Gemini API]
```

The API stores project metadata as `project.json` files and media artifacts under `UPLOAD_DIR`. In Docker Compose, API and worker share the `uploads` named volume and use Redis for Celery and Pub/Sub. The frontend uses REST endpoints and `/ws/{task_id}`. Gemini is an external service called by highlight and timeline generation code. No relational database, object store, vector database, or cloud storage SDK is configured.

### 5. Architecture (detailed, step by step)

#### Data ingestion and API

1. `backend/main.py` constructs the FastAPI app, configures CORS and request logging, includes four API routers, exposes `/ws/{task_id}`, `/api/health`, and `/`.
2. `backend/app/api/upload.py::upload_files` accepts a list of uploads, categorizes by MIME type, reads each entire file into memory, writes it beneath a generated project directory, and writes project metadata to JSON. The configured per-file size limit is checked after reading the body.
3. `backend/app/api/analyze.py::analyze_project` checks for `project.json`, queues `analyze_project_task.delay(project_id)`, and records the task ID and status.

#### Background media pipeline

`backend/app/core/worker.py::analyze_project_task` uses a Celery app whose broker and result backend are both configured from `REDIS_URL`. The task performs these eight numbered stages:

1. **Metadata:** `media_service.get_media_info` calls `ffprobe` for format, duration, dimensions, codecs, and frame rate; results are written back to project JSON.
2. **Audio extraction:** `media_service.extract_audio` uses FFmpeg to produce mono 22.05 kHz PCM WAV from the first audio file or first video with an extractable audio stream.
3. **Audio analysis:** `audio_service.analyze_audio` loads the audio with librosa, estimates tempo and beat times using `librosa.beat.beat_track`, and downsamples absolute waveform samples to at most about 500 points.
4. **Thumbnails:** `media_service.generate_thumbnail` invokes FFmpeg for videos; `generate_image_thumbnail` uses Pillow for images. Thumbnail paths are recorded in project metadata.
5. **Transcription:** `transcription_service.transcribe_audio` constructs a faster-whisper `WhisperModel` and returns timestamped segments and text. The code tries to detect CUDA by importing PyTorch, but PyTorch is not listed in `requirements.txt`; absent that optional import it uses CPU/int8.
6. **Highlight:** if transcription exists, `highlight_service.select_highlight` prompts Gemini with timestamped transcript text for a segment and parses a JSON response.
7. **Crop and subtitles:** when `SMART_CROP_ENABLED`, the worker takes the first video, optionally extracts the selected highlight using `crop_video_segment`, and calls `smart_crop_service.crop_to_vertical`. OpenCV uses a Haar face cascade when a face is detected, otherwise optical-flow-based motion tracking. If a crop succeeds and transcription exists, the worker calls `subtitle_service.add_subtitles` and `generate_srt`.
8. **Timeline:** `ai_service.generate_timeline` sends media descriptions and available BPM/beat information to Gemini, asks for JSON clips and transitions, parses them into Pydantic models, and stores the timeline. If generation returns no timeline, the worker builds a sequential metadata fallback using media durations or a 4-second default.

`websocket_service.publish_progress` publishes JSON messages on `task_progress:{task_id}`. `WebSocketManager.subscribe_and_forward` subscribes to that Redis channel and forwards messages until completion/failure or disconnect.

#### Frontend and inference/serving path

`frontend/src/App.jsx` composes upload, progress, timeline, transcription/highlight, crop preview, and approval components. `useProject.js` manages upload and project/timeline API calls through `src/utils/api.js`. `useWebSocket.js` connects to the task WebSocket and updates UI state from progress events. API and WebSocket origins can be set with `VITE_API_URL` and `VITE_WS_URL`; in local Vite development, `vite.config.js` proxies to localhost by default. The code produces a video crop/subtitle artifact, but the timeline is returned as data; no timeline render/export endpoint is present.

### 6. Models used

| Model | Usage and evidence | Training status |
|---|---|---|
| Google Gemini `gemini-2.0-flash` (configurable via `GEMINI_MODEL`) | API-only generation for transcript-based highlight selection and structured timeline suggestions in `highlight_service.py` and `ai_service.py`. | External hosted model; no fine-tuning or training code is present. |
| faster-whisper model `base.en` (configurable via `WHISPER_MODEL`) | Local speech transcription with timestamped segments in `transcription_service.py`. | Pretrained model loaded by faster-whisper; no training code or training dataset is present. |
| OpenCV Haar cascade `haarcascade_frontalface_default.xml` | Face detection for crop positioning in `smart_crop_service.py`; optical flow is used for motion fallback. | Packaged/pretrained cascade; no model training code is present. |
| librosa beat tracker | Tempo/beat estimation in `audio_service.py`; this is an algorithmic audio-analysis component, not a trained project model. | Not applicable. |

The source contains stale docstrings mentioning GPT-4o-mini and Claude, but imports and runtime configuration use Google Gemini. No PyTorch model class, embedding model, vector store, recommender, or creator-brand matching model is implemented.

### 7. Technologies used

Confirmed from source imports and configuration (declared versions are ranges unless a lockfile is noted):

- **Languages:** Python; JavaScript with React JSX; HTML and CSS.
- **Backend/API:** FastAPI, Starlette middleware, Uvicorn, Pydantic, pydantic-settings, python-multipart.
- **Task queue and messaging:** Celery with Redis broker/result backend; Redis Pub/Sub; `redis.asyncio`; WebSockets.
- **LLM provider:** Google Gemini through `google-generativeai`; default model setting `gemini-2.0-flash`.
- **Speech:** faster-whisper; default model `base.en`. PyTorch is optionally probed but is not declared as a dependency.
- **Audio/data/media:** librosa, NumPy, SoundFile, pydub, FFmpeg/ffprobe, Pillow, OpenCV headless, MoviePy.
- **Frontend:** React 19 and React DOM; Vite 8; `@vitejs/plugin-react`; lucide-react. The frontend `package-lock.json` locks the npm dependency tree.
- **Configuration/runtime:** Pydantic settings, python-dotenv, JSON files.
- **Containers/deployment:** Dockerfiles use Python 3.11 slim and Node 22 Alpine; `docker-compose.yml` defines Redis, API, worker, and frontend with named volumes; `vercel.json` configures a Vite static build and SPA rewrite.
- **System binaries:** Docker backend installs FFmpeg, ImageMagick, OpenGL libraries, and build-essential.
- **Databases/vector stores/cloud SDKs/testing/monitoring:** No database or vector-store product, cloud SDK, automated test framework, metrics platform, or tracing platform is configured in the project files reviewed.

Python requirements use lower bounds rather than exact pins; the repository does not include a Python lockfile.

### 8. Results

**No quantitative results found in the codebase.** The code sets operational defaults such as a 500 MB maximum file size, a 500-point waveform target, eight worker stages, and model/processing parameters; these are configuration or algorithm settings, not measured benchmark outcomes. No accuracy, relevance, latency, throughput, cost, or user-impact evaluation results were found. The README’s feature descriptions are not benchmark evidence.

### 9. Impact of the results

There are no measured model or product results to interpret or compare against a baseline. The presence of pipeline code and output schemas demonstrates implemented functionality, but it does not establish transcription accuracy, highlight relevance, crop quality, timeline quality, processing speed, reliability at scale, or time saved for editors. The eight stages are pipeline steps, not a performance metric.

### 10. Gaps & unverified claims

- **No automated tests found** in the project tree. The documentation and build configuration do not establish correctness across media types or pipeline failure modes.
- **No quantitative evaluation:** There are no saved benchmark datasets/results, quality labels, timing logs, or cost reports. Claims of intelligent or professional results cannot be verified from code alone.
- **README/code mismatch:** The README describes automatic editing and a professional timeline. Code generates a timeline JSON and may create a cropped/subtitled first video, but no full multi-clip timeline renderer/export endpoint is implemented. The README calls the workflow an eight-step pipeline; code does have eight numbered stages, with some grouped work inside stages.
- **Stale model descriptions:** Several comments/docstrings refer to Claude or GPT-4o-mini, whereas the actual provider code is Google Gemini. These comments do not reflect runtime behavior.
- **Gemini is optional in behavior:** Without `GEMINI_API_KEY`, highlight/timeline generation returns `None`; the worker can finish with a sequential fallback timeline. Whisper can also fail and return `None`, so a completed task does not guarantee every AI output exists.
- **Upload handling:** `upload_files` reads the entire file into memory before checking the 500 MB configured limit. It skips unsupported files but does not clean them up as a group, and a later oversized file can leave earlier written files in an incomplete project directory. MIME type is trusted from the request; content is not independently sniffed.
- **Filesystem and scaling:** Project data is stored as local JSON and media files. Correct operation across API and workers requires shared persistent storage (provided locally by Compose); horizontally scaled hosts require a shared storage/database design that is not implemented. There is no authentication, per-user authorization, retention policy, or cleanup workflow evident in these routes.
- **CORS defaults:** `main.py` defaults `CORS_ORIGINS` to `*` while enabling credentials. Production deployments should set an explicit origin list; no deployment-specific secret/origin configuration is checked in.
- **Path validation:** Project and file IDs are interpolated into filesystem paths. Routes do not consistently validate identifiers against path traversal or authorize access to a project.
- **Media processing:** FFmpeg and ImageMagick are system dependencies. Subtitle rendering imports `moviepy.editor`, an API associated with MoviePy 1.x, while requirements allow any `moviepy>=1.0.3` including 2.x; compatibility should be checked. The Docker image installs ImageMagick but does not configure its security policy/font availability. The configured subtitle font may not exist in the container.
- **Model/runtime configuration:** Transcription requests English (`language="en"`) even though the result schema can report other languages. GPU detection depends on optional PyTorch, which is not installed by the declared requirements. The Whisper model is downloaded/loaded at runtime, which affects cold start and network needs.
- **Data/model boundaries:** Gemini receives original filenames, media metadata, and transcript text; no privacy notice, redaction, consent handling, or retention controls appear in the code. The code does not upload video pixels to Gemini, but transcript/context text is sent to the API.
- **Timeline validation:** Gemini JSON is parsed and some transition enum values are normalized, but the implementation does not comprehensively validate clip time ranges, file references, sequence overlap, or output semantics before saving.
- **Task consistency and resilience:** Project JSON is modified by API and worker processes without locking/atomic writes. Queue submission and project status persistence are separate operations. Retry configuration is limited to explicit Gemini rate-limit retries; Celery task retry policy and dead-letter handling are not configured.
- **WebSocket lifecycle:** Redis client lifecycle/shutdown management is not wired into FastAPI lifespan hooks. Redis failures are logged but do not provide an alternate progress transport.
- **Vercel scope:** `vercel.json` supports the static frontend. The Python API, long-running Celery worker, Redis Pub/Sub WebSockets, and persistent media storage are not deployed by that configuration and need separate hosting.
- **Potential dependency mismatch:** `backend/requirements.txt` declares `pydub>=0.25.1`; confirm that version is available in the intended package index. Requirements generally have no upper bounds, so future releases may introduce breaking changes.


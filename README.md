<div align="center">

# 🎬 FrameFlow AI

### Turn long footage into a polished edit, with an AI-assisted workflow.

<p><strong>Upload → Analyze → Review → Edit</strong></p>

![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=111827)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-8B5CF6?style=flat-square)

<br />

**FrameFlow AI** is a full-stack video editing workspace that combines a React interface with a FastAPI service and a background media-analysis pipeline. It can transcribe speech, find a highlight, analyze audio, prepare vertical crops and subtitles, and assemble an editable timeline.

<br />

![FrameFlow pipeline](https://img.shields.io/badge/✦%20Analyze-6366F1?style=for-the-badge)　→　![Review](https://img.shields.io/badge/◉%20Review-8B5CF6?style=for-the-badge)　→　![Create](https://img.shields.io/badge/▶%20Create-EC4899?style=for-the-badge)

</div>

---

## ✨ What it does

| Capability | How it helps |
|---|---|
| **Media intake** | Upload video, audio, and image assets into a project. |
| **Speech transcription** | Generate timestamped speech segments with faster-whisper. |
| **Highlight selection** | Ask Gemini to identify a compelling excerpt from the transcript. |
| **Audio analysis** | Inspect audio and estimate BPM and waveform data with librosa. |
| **Vertical reframing** | Use OpenCV to prepare portrait crops and subject-aware framing. |
| **Captions and timeline** | Generate subtitle assets and an AI-assisted editable timeline. |
| **Live progress** | Stream worker progress to the interface over WebSockets and Redis. |

## 🎛️ Design system

The interface is organized like a focused editing suite: a dark neutral canvas keeps attention on media, compact panels group project controls, and a bright indigo-to-violet accent marks active tools and progress. Timeline and status views prioritize scanability, with restrained motion used for feedback rather than decoration. The visual language is implemented in the frontend CSS and can be tuned there as the product grows.

## 🧭 Processing flow

> **Project documentation:** See [PROJECTS_DOCUMENTATION.md](PROJECTS_DOCUMENTATION.md) for an implementation-based architecture, technology inventory, results review, and limitations.

```mermaid
flowchart LR
    A[Upload media] --> B[Extract metadata]
    B --> C[Extract and analyze audio]
    C --> D[Generate thumbnails]
    D --> E[Transcribe speech]
    E --> F[Select highlight]
    F --> G[Crop and subtitle]
    G --> H[Build timeline]
    H --> I[Review and approve]
    C -. progress .-> J[(Redis Pub/Sub)]
    D -. progress .-> J
    E -. progress .-> J
    F -. progress .-> J
    G -. progress .-> J
    H -. progress .-> J
    J --> K[Browser WebSocket]
```

## 🏗️ System architecture

```mermaid
flowchart TB
    U[Browser · React + Vite] -->|REST API| A[FastAPI]
    U <-->|WebSocket| A
    A -->|enqueue analysis| R[(Redis)]
    W[Celery worker] -->|consume jobs| R
    A --> S[(Shared uploads volume)]
    W --> S
    W -->|publish progress| R
    W --> F[FFmpeg · librosa · Whisper · OpenCV]
    W --> G[Gemini API]
```

The API and worker must share the same upload storage. In Docker Compose they use a shared local volume. For a multi-host production deployment, use shared object storage and adapt the upload/media paths accordingly.

## 🚀 Quick start with Docker

### Prerequisites

- Docker Desktop or Docker Engine with the Compose plugin
- A Gemini API key for AI highlight and timeline generation

```powershell
Copy-Item backend/.env.example backend/.env
# Edit backend/.env and set GEMINI_API_KEY
docker compose up --build
```

Open the frontend at **http://localhost:5173** and API docs at **http://localhost:8000/docs**. Compose starts Redis, the API, the Celery worker, and the Vite frontend. Uploaded media is persisted in the `uploads` volume.

Stop services with `Ctrl+C`, or run `docker compose down`. Add `-v` to remove the local uploaded-media volume.

## 🧰 Local development

### Backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env: set GEMINI_API_KEY and REDIS_URL if needed
uvicorn main:app --reload --port 8000
```

Run Redis and the worker in separate terminals (with the backend virtual environment active):

```powershell
celery -A app.core.worker.celery worker --loglevel=info --pool=solo
```

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Vite proxies `/api` and `/ws` to the local backend by default. For production builds, set `VITE_API_URL` and `VITE_WS_URL` as described below.

## ☁️ Vercel frontend deployment

The **frontend** is a Vite static site and can be deployed to Vercel. The Python API and Celery worker are persistent media-processing services; Vercel Functions do not replace that stack. Host the API, worker, Redis, and shared media storage on infrastructure suited to long-running jobs, then point the Vercel frontend at them.

1. Import this repository into Vercel and set the **Root Directory** to `frontend`.
2. Use the Vite defaults: build command `npm run build`, output directory `dist`, install command `npm ci`.
3. Set `VITE_API_URL` to the public API origin, for example `https://api.example.com` (no trailing `/api`).
4. Set `VITE_WS_URL` to the public WebSocket origin, for example `wss://api.example.com`.
5. Configure the API host's CORS policy to allow the deployed Vercel origin and expose the API and WebSocket routes over HTTPS/WSS.

These `VITE_` values are embedded into the public browser bundle. Never put secret keys in them. Configure `GEMINI_API_KEY` only on the backend host. Vercel deployment of the frontend alone does not provide the API, Redis, Celery worker, or persistent media storage.

## ⚙️ Configuration

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | empty | Gemini API credential; required for Gemini features. |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Model used for AI tasks. |
| `REDIS_URL` | `redis://localhost:6379/0` | Celery broker/result backend and progress pub/sub. |
| `WHISPER_MODEL` | `base.en` | faster-whisper model size. |
| `UPLOAD_DIR` | `./uploads` | Project and generated media storage. |
| `MAX_FILE_SIZE_MB` | `500` | Per-upload file size limit. |
| `SMART_CROP_ENABLED` | `true` | Enable OpenCV crop processing. |
| `SUBTITLE_FONT` | `Franklin-Gothic` | Subtitle font family. |
| `SUBTITLE_COLOR` | `#2699ff` | Subtitle text color. |
| `VITE_API_URL` | empty | Public API origin for the frontend build. |
| `VITE_WS_URL` | empty | Public WebSocket origin for the frontend build. |

See [`backend/.env.example`](backend/.env.example) for the backend environment template.

## 🔌 API overview

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/api/upload` | Upload media and create a project. |
| `POST` | `/api/analyze/{project_id}` | Enqueue the analysis pipeline. |
| `GET` | `/api/projects/{project_id}` | Read project metadata. |
| `GET` | `/api/projects/{project_id}/thumbnail/{file_id}` | Read a generated thumbnail. |
| `GET` | `/api/timeline/{project_id}` | Read the generated timeline. |
| `POST` | `/api/timeline/{project_id}/approve` | Approve a timeline. |
| `WS` | `/ws/{task_id}` | Receive live job progress. |
| `GET` | `/api/health` | Check API health. |

Interactive documentation is available at `/docs` on the API host.

## 🗂️ Repository map

```text
.
├── backend/
│   ├── app/api/          # Upload, analysis, project, and timeline routes
│   ├── app/core/         # Settings and Celery pipeline
│   ├── app/services/     # AI, audio, video, transcription, and WebSocket services
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/              # React app, components, hooks, and API client
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── vercel.json
└── README.md
```

## 🪪 License and author

Released under the MIT License. See [`LICENSE`](LICENSE).

**Built by Keshav**

</div>

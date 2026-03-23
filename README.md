# MediaForge — Full Stack Media Processing App

A full-stack web application that lets users submit a media URL and process it using **FFmpeg via Python's `subprocess` module**. Built with **FastAPI** (backend) and **React + Vite** (frontend).

---

## Architecture

```
Browser (React)
    │
    │  POST /process  { url, operation }
    ▼
FastAPI (Python)
    ├── Download media via urllib
    ├── Run FFmpeg via subprocess (mandatory)
    │     ├── thumbnail  → extract frame @ 2s   (JPEG)
    │     ├── compress   → H.264 re-encode       (MP4)
    │     └── extract_audio → audio strip        (MP3)
    └── Serve output file → /output/<filename>
    ▼
Browser displays image / video player / audio player + download link
```

---

## Supported Operations

| Operation | FFmpeg Command | Output |
|-----------|----------------|--------|
| Thumbnail | `-ss 00:00:02 -vframes 1 -q:v 2` | JPEG image |
| Compress | `-vcodec libx264 -crf 28 -preset fast -acodec aac` | MP4 video |
| Extract Audio | `-vn -acodec libmp3lame -b:a 192k` | MP3 audio |

---

## Prerequisites

### Local (without Docker)
- Python 3.10+
- Node.js 18+
- **FFmpeg** installed and available in `$PATH`
  - Ubuntu/Debian: `sudo apt install ffmpeg`
  - macOS: `brew install ffmpeg`
  - Windows: Download from https://ffmpeg.org/download.html

### Docker
- Docker + Docker Compose

---

## Setup & Run

### Option 1 — Docker (Recommended)

```bash
# Clone the repo
git clone https://github.com/<your-username>/mediaforge.git
cd mediaforge

# Build and start both services
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

---

### Option 2 — Local (Manual)

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## API Reference

### `POST /process`

**Request body:**
```json
{
  "url": "https://example.com/video.mp4",
  "operation": "thumbnail"
}
```

`operation` values: `thumbnail` | `compress` | `extract_audio`

**Success response:**
```json
{
  "status": "success",
  "output": "/output/abc123_thumb.jpg"
}
```

**Error response:**
```json
{
  "status": "error",
  "message": "FFmpeg processing failed (code 1): ..."
}
```

---

### `GET /health`

Returns server health and FFmpeg availability:
```json
{
  "status": "ok",
  "ffmpeg_available": true
}
```

---

## Example API Usage (curl)

```bash
# Thumbnail
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.w3schools.com/html/mov_bbb.mp4","operation":"thumbnail"}'

# Compress
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.w3schools.com/html/mov_bbb.mp4","operation":"compress"}'

# Extract Audio
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.w3schools.com/html/mov_bbb.mp4","operation":"extract_audio"}'
```

---

## Sample Test URL

```
https://www.w3schools.com/html/mov_bbb.mp4
```
(Small, publicly accessible MP4 — perfect for testing all three operations.)

---

## Error Handling

| Scenario | Handled |
|---|---|
| Invalid / malformed URL | ✅ Returns error before download |
| Unreachable URL | ✅ urllib.error caught |
| Unsupported operation | ✅ Validated before processing |
| FFmpeg not found | ✅ Returns friendly message |
| FFmpeg failure (non-zero exit) | ✅ Captures stderr |
| subprocess timeout (5 min) | ✅ TimeoutExpired caught |
| Empty downloaded file | ✅ Checked before FFmpeg |
| Server crash on large files | ✅ Streams in 256 KB chunks |

---

## Security

- URL scheme restricted to `http`/`https` only
- FFmpeg called with `args as a list` — no `shell=True`, no injection possible
- Input files stored with unique UUIDs — no path traversal
- Input files deleted after processing (temp cleanup)

---

## Bonus Features Implemented

- [x] Loading indicator with animated progress bar
- [x] Docker setup (frontend + backend via docker-compose)
- [x] NGINX reverse proxy in frontend container
- [x] Clean error messages with stderr excerpt
- [x] Health check endpoint
- [x] Async processing (FastAPI async + executor for blocking calls)

---

## Project Structure

```
mediaforge/
├── backend/
│   ├── main.py              # FastAPI app
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── temp/                # temporary input files (auto-cleaned)
│   └── output/              # processed output files (served via /output/)
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # main React component
│   │   ├── index.css        # dark theme styles
│   │   └── main.jsx         # entry point
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   ├── nginx.conf           # nginx config for production container
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Assumptions

1. FFmpeg must be installed on the host machine when running locally (the Docker image installs it automatically).
2. Output files are stored indefinitely — add a cron job or scheduled cleanup for production use.
3. The app does not authenticate users; it is intended for internal/demo use.
4. Video formats supported: `.mp4`, `.mov`, `.avi`, `.mkv`, `.webm`, `.flv`, `.m4v`.

import os
import uuid
import asyncio
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# ── directories ──────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
UPLOAD_DIR  = BASE_DIR / "temp"
OUTPUT_DIR  = BASE_DIR / "output"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ── lifespan (startup / shutdown) ────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    for f in UPLOAD_DIR.iterdir():
        try: f.unlink()
        except Exception: pass

app = FastAPI(title="Media Processor API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/output", StaticFiles(directory=OUTPUT_DIR), name="output")

class ProcessRequest(BaseModel):
    url: str
    operation: str

class ProcessResponse(BaseModel):
    status: str
    output: str | None = None
    message: str | None = None

ALLOWED_SCHEMES = {"http", "https"}
SUPPORTED_EXTS  = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".m4v"}
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-8.1-essentials_build\bin\ffmpeg.exe"

def validate_url(url: str) -> bool:
    import urllib.parse
    parsed = urllib.parse.urlparse(url)
    return parsed.scheme in ALLOWED_SCHEMES and bool(parsed.netloc)

def download_media(url: str, dest: Path, timeout: int = 60) -> None:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 MediaProcessor/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as f:
        while chunk := resp.read(1024 * 256):
            f.write(chunk)

def run_ffmpeg(args: list[str], timeout: int = 300) -> tuple[int, str]:
    try:
        args[0] = FFMPEG_PATH
        result = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        return result.returncode, result.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return -1, "FFmpeg process timed out."
    except FileNotFoundError:
        return -2, "FFmpeg not found. Please install FFmpeg on the server."

def get_extension(url: str) -> str:
    path = url.split("?")[0]
    ext  = Path(path).suffix.lower()
    return ext if ext in SUPPORTED_EXTS else ".mp4"

@app.post("/process", response_model=ProcessResponse)
async def process_media(req: ProcessRequest):
    if not validate_url(req.url):
        return ProcessResponse(status="error", message="Invalid URL provided.")

    operation = req.operation.lower().strip()
    if operation not in {"thumbnail", "compress", "extract_audio"}:
        return ProcessResponse(status="error", message=f"Unsupported operation: {operation}")

    job_id   = uuid.uuid4().hex
    ext      = get_extension(req.url)
    in_path  = UPLOAD_DIR / f"{job_id}_input{ext}"

    try:
        try:
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: download_media(req.url, in_path)
            )
        except urllib.error.URLError as e:
            return ProcessResponse(status="error", message=f"Failed to download media: {e.reason}")
        except Exception as e:
            return ProcessResponse(status="error", message=f"Download error: {str(e)}")

        if not in_path.exists() or in_path.stat().st_size == 0:
            return ProcessResponse(status="error", message="Downloaded file is empty or missing.")

        if operation == "thumbnail":
            out_path = OUTPUT_DIR / f"{job_id}_thumb.jpg"
            ffmpeg_args = [
                "ffmpeg", "-y",
                "-i", str(in_path),
                "-ss", "00:00:02",
                "-vframes", "1",
                "-q:v", "2",
                str(out_path),
            ]
        elif operation == "compress":
            out_path = OUTPUT_DIR / f"{job_id}_compressed.mp4"
            ffmpeg_args = [
                "ffmpeg", "-y",
                "-i", str(in_path),
                "-vcodec", "libx264",
                "-crf", "28",
                "-preset", "fast",
                "-acodec", "aac",
                "-b:a", "128k",
                str(out_path),
            ]
        else:
            out_path = OUTPUT_DIR / f"{job_id}_audio.mp3"
            ffmpeg_args = [
                "ffmpeg", "-y",
                "-i", str(in_path),
                "-vn",
                "-acodec", "libmp3lame",
                "-b:a", "192k",
                str(out_path),
            ]

        rc, stderr = await asyncio.get_event_loop().run_in_executor(
            None, lambda: run_ffmpeg(ffmpeg_args)
        )

        if rc != 0:
            if rc == -2:
                return ProcessResponse(status="error", message=stderr)
            return ProcessResponse(
                status="error",
                message=f"FFmpeg processing failed (code {rc}): {stderr[-500:]}",
            )

        if not out_path.exists():
            return ProcessResponse(status="error", message="Output file was not created by FFmpeg.")

        output_url = f"/output/{out_path.name}"
        return ProcessResponse(status="success", output=output_url)

    finally:
        try:
            if in_path.exists():
                in_path.unlink()
        except Exception:
            pass

@app.get("/health")
async def health():
    rc, _ = run_ffmpeg([FFMPEG_PATH, "-version"])
    return {
        "status": "ok",
        "ffmpeg_available": rc == 0,
    }
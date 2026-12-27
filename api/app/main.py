import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.config import get_settings
from app.db import get_db, init_db
from app.routers import answers, auth_routes, elder, families, media, verses
from scripts.import_verses import import_all
from worker.main import loop as worker_loop


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if not settings.is_local and settings.app_secret in ("", "dev-only-change-me"):
        raise RuntimeError("APP_SECRET must be set in production")
    init_db()
    with get_db() as db:
        ch_row = db.execute("select count(*) as n from chapters").fetchone()
        v_row = db.execute("select count(*) as n from verses").fetchone()
    if not ch_row or ch_row["n"] < 18 or not v_row or v_row["n"] < 700:
        import_all()
    thread = threading.Thread(target=worker_loop, daemon=True)
    thread.start()
    yield


settings = get_settings()
allowed_origins = [
    origin.strip().rstrip("/")
    for origin in settings.app_origin.split(",")
    if origin.strip()
]
for dev_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
    if dev_origin not in allowed_origins:
        allowed_origins.append(dev_origin)

app = FastAPI(title="Ghar Ki Gita", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Accept-Ranges", "Content-Range", "Content-Length"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
    return response

app.include_router(auth_routes.router)
app.include_router(verses.router)
app.include_router(families.router)
app.include_router(answers.router)
app.include_router(elder.router)
app.include_router(media.router)


@app.get("/health")
def health():
    with get_db() as db:
        verses = db.execute("select count(*) as n from verses").fetchone()["n"]
        queued = db.execute("select count(*) as n from jobs where status = 'queued'").fetchone()["n"]
        cached_clips = db.execute(
            "select count(*) as n from verse_content where audio_path is not null"
        ).fetchone()["n"]
    return {
        "ok": True,
        "verses": verses,
        "queued_jobs": queued,
        "cached_verse_clips": cached_clips,
        "sarvam": bool(settings.sarvam_api_key),
        "mode": settings.app_mode,
        "auth": "google" if (not settings.is_local and settings.supabase_url) else "local",
        "storage": "supabase" if (not settings.is_local and settings.supabase_url) else "local",
    }

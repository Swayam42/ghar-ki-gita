from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.config import get_settings
from app.storage import get_bytes, local_path, put_bytes, verify_local_token

router = APIRouter()


@router.put("/media/upload")
async def upload_local(
    request: Request,
    bucket: str = Query(...),
    key: str = Query(...),
    exp: int = Query(...),
    token: str = Query(...),
):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    if not verify_local_token("upload", bucket, key, exp, token):
        raise HTTPException(403, "Upload link expired")
    data = await request.body()
    if not data:
        raise HTTPException(400, "Empty recording")
    if len(data) > get_settings().max_audio_bytes:
        raise HTTPException(400, "Recording is too large")
    put_bytes(bucket, key, data)
    return {"ok": True, "bytes": len(data)}


@router.get("/media/download")
def download_local(
    bucket: str = Query(...),
    key: str = Query(...),
    exp: int = Query(...),
    token: str = Query(...),
):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    if not verify_local_token("download", bucket, key, exp, token):
        raise HTTPException(403, "Listen link expired")
    path = local_path(bucket, key)
    if not path.exists():
        raise HTTPException(404, "Not found")
    data = get_bytes(bucket, key)
    media = "audio/mpeg" if key.endswith(".mp3") else "application/octet-stream"
    if key.endswith(".m4a"):
        media = "audio/mp4"
    if key.endswith(".webm"):
        media = "audio/webm"
    if key.endswith(".ogg"):
        media = "audio/ogg"
    if key.endswith(".wav"):
        media = "audio/wav"
    if key.endswith(".zip"):
        media = "application/zip"
    return Response(content=data, media_type=media)

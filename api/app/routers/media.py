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


def _media_type(key: str) -> str:
    if key.endswith(".mp3"):
        return "audio/mpeg"
    if key.endswith(".m4a"):
        return "audio/mp4"
    if key.endswith(".webm"):
        return "audio/webm"
    if key.endswith(".ogg"):
        return "audio/ogg"
    if key.endswith(".wav"):
        return "audio/wav"
    if key.endswith(".zip"):
        return "application/zip"
    return "application/octet-stream"


def _range_bounds(header: str | None, size: int) -> tuple[int, int] | None:
    if not header or not header.startswith("bytes=") or size <= 0:
        return None
    start_text, _, end_text = header[6:].partition("-")
    try:
        if start_text:
            start = int(start_text)
            end = int(end_text) if end_text else size - 1
        elif end_text:
            start = max(size - int(end_text), 0)
            end = size - 1
        else:
            return None
    except ValueError:
        return None
    if start < 0 or start >= size or end < start:
        return None
    return start, min(end, size - 1)


@router.get("/media/download")
def download_local(
    request: Request,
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
    media = _media_type(key)
    headers = {"Accept-Ranges": "bytes"}
    bounds = _range_bounds(request.headers.get("range"), len(data))
    if bounds:
        start, end = bounds
        chunk = data[start : end + 1]
        headers["Content-Range"] = f"bytes {start}-{end}/{len(data)}"
        return Response(content=chunk, status_code=206, media_type=media, headers=headers)
    return Response(content=data, media_type=media, headers=headers)

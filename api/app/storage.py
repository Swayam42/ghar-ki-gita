from __future__ import annotations

import hashlib
import hmac
import time
from pathlib import Path
from urllib.parse import quote

from app.config import get_settings


def _sign(payload: str) -> str:
    secret = get_settings().app_secret.encode()
    return hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()


def local_path(bucket: str, key: str) -> Path:
    root = get_settings().local_storage_path
    path = (root / bucket / key).resolve()
    if not str(path).startswith(str(root.resolve())):
        raise ValueError("Invalid storage path")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def put_bytes(bucket: str, key: str, data: bytes) -> None:
    settings = get_settings()
    if settings.is_local or not settings.supabase_url:
        path = local_path(bucket, key)
        path.write_bytes(data)
        return
    import httpx

    url = f"{settings.supabase_url}/storage/v1/object/{bucket}/{key}"
    headers = {
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "apikey": settings.supabase_service_role_key,
        "Content-Type": "application/octet-stream",
        "x-upsert": "true",
    }
    response = httpx.put(url, content=data, headers=headers, timeout=60)
    response.raise_for_status()


def get_bytes(bucket: str, key: str) -> bytes:
    settings = get_settings()
    if settings.is_local or not settings.supabase_url:
        return local_path(bucket, key).read_bytes()
    import httpx

    url = f"{settings.supabase_url}/storage/v1/object/{bucket}/{key}"
    headers = {
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "apikey": settings.supabase_service_role_key,
    }
    response = httpx.get(url, headers=headers, timeout=60)
    response.raise_for_status()
    return response.content


def exists(bucket: str, key: str) -> bool:
    settings = get_settings()
    if settings.is_local or not settings.supabase_url:
        return local_path(bucket, key).exists()
    try:
        get_bytes(bucket, key)
        return True
    except Exception:
        return False


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def signed_upload_url(bucket: str, key: str) -> str:
    settings = get_settings()
    if settings.is_local or not settings.supabase_url:
        exp = int(time.time()) + settings.upload_ttl_seconds
        payload = f"upload:{bucket}:{key}:{exp}"
        token = _sign(payload)
        return (
            f"{settings.api_public_url}/media/upload"
            f"?bucket={quote(bucket)}&key={quote(key)}&exp={exp}&token={token}"
        )
    import httpx

    url = f"{settings.supabase_url}/storage/v1/object/upload/sign/{bucket}/{key}"
    headers = {
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "apikey": settings.supabase_service_role_key,
    }
    response = httpx.post(url, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    signed = data.get("url") or data.get("signedURL") or data.get("signedUrl")
    if signed and signed.startswith("http"):
        return signed
    return f"{settings.supabase_url}/storage/v1{signed}"


def signed_download_url(bucket: str, key: str) -> str:
    settings = get_settings()
    if settings.is_local or not settings.supabase_url:
        exp = int(time.time()) + settings.download_ttl_seconds
        payload = f"download:{bucket}:{key}:{exp}"
        token = _sign(payload)
        return (
            f"{settings.api_public_url}/media/download"
            f"?bucket={quote(bucket)}&key={quote(key)}&exp={exp}&token={token}"
        )
    import httpx

    url = f"{settings.supabase_url}/storage/v1/object/sign/{bucket}/{key}"
    headers = {
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "apikey": settings.supabase_service_role_key,
        "Content-Type": "application/json",
    }
    response = httpx.post(
        url,
        headers=headers,
        json={"expiresIn": settings.download_ttl_seconds},
        timeout=30,
    )
    response.raise_for_status()
    signed = response.json().get("signedURL") or response.json().get("signedUrl")
    if signed and signed.startswith("http"):
        return signed
    return f"{settings.supabase_url}/storage/v1{signed}"


def verify_local_token(kind: str, bucket: str, key: str, exp: int, token: str) -> bool:
    if exp < int(time.time()):
        return False
    payload = f"{kind}:{bucket}:{key}:{exp}"
    return hmac.compare_digest(_sign(payload), token)

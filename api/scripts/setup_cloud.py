"""Create private Supabase buckets. Does not print secrets."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api"))

from app.config import get_settings  # noqa: E402

BUCKETS = ("verse-audio", "family-audio", "exports")


def main() -> int:
    settings = get_settings()
    missing = [
        name
        for name, value in (
            ("SUPABASE_URL", settings.supabase_url),
            ("SUPABASE_SERVICE_ROLE_KEY", settings.supabase_service_role_key),
        )
        if not value
    ]
    if missing:
        print("Add these to .env first: " + ", ".join(missing))
        return 1

    headers = {
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "apikey": settings.supabase_service_role_key,
        "Content-Type": "application/json",
    }
    base = settings.supabase_url.rstrip("/")
    for bucket in BUCKETS:
        response = httpx.post(
            f"{base}/storage/v1/bucket",
            headers=headers,
            json={"id": bucket, "name": bucket, "public": False},
            timeout=30,
        )
        if response.status_code in (200, 201):
            print(f"Created private bucket {bucket}")
            continue
        if response.status_code in (400, 409) and "already" in response.text.lower():
            print(f"Private bucket {bucket} already exists")
            continue
        print(f"Could not create {bucket}: HTTP {response.status_code}")
        return 1
    print("Apply supabase/migrations in order, then set APP_MODE=production.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

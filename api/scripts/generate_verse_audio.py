"""Generate and cache one Bulbul clip. Never loops all 700 verses."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api"))

from app.config import get_settings
from app.db import get_db, init_db
from app.services.jobs import enqueue
from app.services.verse_audio import find_cached, recite_ref
from worker.jobs import generate_verse_audio


def main() -> None:
    parser = argparse.ArgumentParser(description="Cache one verse clip with Bulbul v4 Flash")
    parser.add_argument("--chapter", type=int, default=1)
    parser.add_argument("--verse", type=int, default=1)
    parser.add_argument("--lang", choices=("en", "hi"), default="en")
    args = parser.parse_args()

    if not get_settings().sarvam_api_key:
        raise SystemExit("Set SARVAM_API_KEY before generating verse audio")

    init_db()
    with get_db() as db:
        row = db.execute(
            "select id from verses where chapter = ? and verse = ?",
            (args.chapter, args.verse),
        ).fetchone()
        if not row:
            raise SystemExit("Verse not found")
    cached = find_cached(row["id"])
    if cached:
        print(f"Already cached: {cached}")
        return

    ref = recite_ref(row["id"])
    enqueue("generate_verse_audio", ref)
    generate_verse_audio(ref)
    print(f"Cached verse {args.chapter}.{args.verse}")


if __name__ == "__main__":
    main()

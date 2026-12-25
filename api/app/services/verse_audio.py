"""One cached Bulbul recitation per verse, shared by every signed-in listener."""

from __future__ import annotations

from app.db import get_db
from app.storage import exists


def recite_ref(verse_id: int) -> str:
    return f"{verse_id}:recite"


def recite_key(chapter: int, verse: int) -> str:
    return f"verses/{chapter}-{verse}-recite.mp3"


def find_cached(verse_id: int) -> str | None:
    with get_db() as db:
        rows = db.execute(
            """
            select audio_path from verse_content
            where verse_id = ? and audio_path is not null
            """,
            (verse_id,),
        ).fetchall()
    for row in rows:
        path = row["audio_path"]
        if path and exists("verse-audio", path):
            return path
    return None


def remember(verse_id: int, path: str) -> None:
    """Point both languages at the same file without clearing the written example."""
    with get_db() as db:
        for lang in ("en", "hi"):
            db.execute(
                """
                insert into verse_content (verse_id, lang, audio_path)
                values (?, ?, ?)
                on conflict(verse_id, lang) do update set audio_path = excluded.audio_path
                """,
                (verse_id, lang, path),
            )

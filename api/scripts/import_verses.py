from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api"))

from app.config import get_settings
from app.db import get_db, init_db

LIFE_EXAMPLES_PATH = ROOT / "data" / "verses" / "life_examples.json"


def load_life_examples() -> dict:
    if not LIFE_EXAMPLES_PATH.exists():
        return {}
    return json.loads(LIFE_EXAMPLES_PATH.read_text(encoding="utf-8"))


def join_lines(value) -> str:
    if isinstance(value, list):
        return "\n".join(value)
    return value or ""


def import_all() -> int:
    settings = get_settings()
    init_db()
    verses = json.loads(settings.verses_path.read_text(encoding="utf-8"))
    chapters = json.loads(settings.chapters_path.read_text(encoding="utf-8"))

    life_examples = load_life_examples()

    with get_db() as db:
        for chapter in chapters:
            db.execute(
                """
                insert into chapters (
                  chapter, name_sanskrit, name_english, name_hindi, verse_count, summary
                ) values (?, ?, ?, ?, ?, ?)
                on conflict(chapter) do update set
                  name_sanskrit = excluded.name_sanskrit,
                  name_english = excluded.name_english,
                  name_hindi = excluded.name_hindi,
                  verse_count = excluded.verse_count,
                  summary = excluded.summary
                """,
                (
                    chapter["chapter"],
                    chapter["name_sanskrit"],
                    chapter["name_english"],
                    chapter.get("name_hindi"),
                    chapter["verses"],
                    chapter.get("summary"),
                ),
            )

        count = 0
        for item in verses:
            db.execute(
                """
                insert into verses (
                  chapter, verse, speaker, sanskrit, iast, meaning_en, meaning_hi
                ) values (?, ?, ?, ?, ?, ?, ?)
                on conflict(chapter, verse) do update set
                  speaker = excluded.speaker,
                  sanskrit = excluded.sanskrit,
                  iast = excluded.iast,
                  meaning_en = excluded.meaning_en,
                  meaning_hi = excluded.meaning_hi
                """,
                (
                    item["chapter"],
                    item["verse"],
                    item.get("speaker"),
                    join_lines(item.get("sanskrit")),
                    join_lines(item.get("iast")),
                    item.get("meaning_english") or item.get("translation_besant_1922") or "",
                    item.get("meaning_hindi"),
                ),
            )
            row = db.execute(
                "select id from verses where chapter = ? and verse = ?",
                (item["chapter"], item["verse"]),
            ).fetchone()
            verse_id = row["id"]
            key = f"{item['chapter']}.{item['verse']}"
            lived = life_examples.get(key) or {}
            db.execute(
                """
                insert into verse_content (verse_id, lang, example, reviewed)
                values (?, 'en', ?, false)
                on conflict(verse_id, lang) do update set example = excluded.example
                """,
                (verse_id, lived.get("en") or item.get("summary_english")),
            )
            db.execute(
                """
                insert into verse_content (verse_id, lang, example, reviewed)
                values (?, 'hi', ?, false)
                on conflict(verse_id, lang) do update set example = excluded.example
                """,
                (verse_id, lived.get("hi") or item.get("summary_hindi")),
            )
            count += 1
    return count


if __name__ == "__main__":
    total = import_all()
    print(f"Imported {total} verses")

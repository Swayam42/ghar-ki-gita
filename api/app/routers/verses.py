from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import current_user, optional_user
from app.config import get_settings
from app.db import get_db
from app.services.jobs import enqueue
from app.services.verse_audio import find_cached, recite_ref, remember
from app.storage import exists, signed_download_url

router = APIRouter()


class ReadBody(BaseModel):
    verse_id: int


def serialize_verse(row: dict, lang: str = "en") -> dict:
    meaning = row["meaning_hi"] if lang == "hi" and row.get("meaning_hi") else row["meaning_en"]
    example = row.get("example_hi") if lang == "hi" else row.get("example_en")
    preferred = row.get("audio_hi") if lang == "hi" else row.get("audio_en")
    audio_path = preferred or row.get("audio_en") or row.get("audio_hi")
    if audio_path and not exists("verse-audio", audio_path):
        audio_path = None
    audio_url = signed_download_url("verse-audio", audio_path) if audio_path else None
    return {
        "id": row["id"],
        "chapter": row["chapter"],
        "verse": row["verse"],
        "speaker": row.get("speaker"),
        "sanskrit": row["sanskrit"],
        "iast": row.get("iast"),
        "meaning": meaning,
        "meaning_en": row["meaning_en"],
        "meaning_hi": row.get("meaning_hi"),
        "example": example,
        "audio_url": audio_url,
        "audio_pending": False,
        "chapter_name": row.get("chapter_name"),
    }


def verse_audio_pending(verse_id: int) -> bool:
    with get_db() as db:
        job = db.execute(
            "select status from jobs where kind = ? and ref_id = ?",
            ("generate_verse_audio", recite_ref(verse_id)),
        ).fetchone()
    return bool(job and job["status"] in ("queued", "running"))


def queue_verse_audio(verse_id: int) -> bool:
    """Enqueue at most one Bulbul job. A stored file is never spoken again."""
    if not get_settings().sarvam_api_key:
        return False
    cached = find_cached(verse_id)
    if cached:
        remember(verse_id, cached)
        return False
    ref = recite_ref(verse_id)
    with get_db() as db:
        job = db.execute(
            "select id, status from jobs where kind = ? and ref_id = ?",
            ("generate_verse_audio", ref),
        ).fetchone()
        if job and job["status"] == "done":
            db.execute(
                """
                update jobs
                set status = 'queued', attempts = 0, error = null,
                    locked_at = null, run_after = null
                where id = ?
                """,
                (job["id"],),
            )
            return True
        if job and job["status"] in ("queued", "running"):
            return True
    enqueue("generate_verse_audio", ref)
    return True


VERSE_SELECT = """
select v.*,
  c.name_english as chapter_name,
  en.example as example_en,
  hi.example as example_hi,
  en.audio_path as audio_en,
  hi.audio_path as audio_hi
from verses v
left join chapters c on c.chapter = v.chapter
left join verse_content en on en.verse_id = v.id and en.lang = 'en'
left join verse_content hi on hi.verse_id = v.id and hi.lang = 'hi'
"""


@router.get("/chapters")
def list_chapters(user=Depends(optional_user)):
    lang_user = user["id"] if user else None
    with get_db() as db:
        chapters = db.execute("select * from chapters order by chapter").fetchall()
        progress = {}
        if lang_user:
            rows = db.execute(
                """
                select v.chapter, count(distinct r.verse_id) as n
                from reads r join verses v on v.id = r.verse_id
                where r.user_id = ?
                group by v.chapter
                """,
                (lang_user,),
            ).fetchall()
            progress = {r["chapter"]: r["n"] for r in rows}
    return [
        {**ch, "read_count": progress.get(ch["chapter"], 0)}
        for ch in chapters
    ]


@router.get("/verses")
def list_verses(chapter: int | None = None, user=Depends(optional_user)):
    lang = user["language"] if user else "en"
    with get_db() as db:
        if chapter:
            rows = db.execute(
                VERSE_SELECT + " where v.chapter = ? order by v.verse",
                (chapter,),
            ).fetchall()
        else:
            rows = db.execute(VERSE_SELECT + " order by v.chapter, v.verse").fetchall()
        read_ids = set()
        if user:
            reads = db.execute(
                "select verse_id from reads where user_id = ?",
                (user["id"],),
            ).fetchall()
            read_ids = {r["verse_id"] for r in reads}
    return [{**serialize_verse(r, lang), "read": r["id"] in read_ids} for r in rows]


@router.get("/verses/today")
def today_verse(user=Depends(current_user)):
    lang = user["language"]
    with get_db() as db:
        nxt = db.execute(
            """
            select v.id from verses v
            where v.id not in (select verse_id from reads where user_id = ?)
            order by v.chapter, v.verse
            limit 1
            """,
            (user["id"],),
        ).fetchone()
        if not nxt:
            nxt = db.execute("select id from verses order by chapter, verse limit 1").fetchone()
        row = db.execute(VERSE_SELECT + " where v.id = ?", (nxt["id"],)).fetchone()
        reads_today = db.execute(
            "select count(*) as n from reads where user_id = ? and read_on = ?",
            (user["id"], date.today().isoformat()),
        ).fetchone()["n"]
        total_read = db.execute(
            "select count(distinct verse_id) as n from reads where user_id = ?",
            (user["id"],),
        ).fetchone()["n"]
    verse = serialize_verse(row, lang)
    verse["audio_pending"] = verse_audio_pending(row["id"])
    verse["reads_today"] = reads_today
    verse["daily_target"] = user["daily_target"]
    verse["verses_read"] = total_read
    verse["total_verses"] = 700
    return verse


@router.get("/verses/{verse_id}")
def get_verse(verse_id: int, user=Depends(optional_user)):
    lang = user["language"] if user else "en"
    with get_db() as db:
        row = db.execute(VERSE_SELECT + " where v.id = ?", (verse_id,)).fetchone()
        if not row:
            row = db.execute(
                VERSE_SELECT + " where v.chapter = ? and v.verse = 1",
                (verse_id,),
            ).fetchone()
    if not row:
        raise HTTPException(404, "Not found")
    data = serialize_verse(row, lang)
    data["audio_pending"] = verse_audio_pending(row["id"])
    with get_db() as db:
        prev_row = db.execute(
            """
            select id from verses
            where chapter < ? or (chapter = ? and verse < ?)
            order by chapter desc, verse desc
            limit 1
            """,
            (row["chapter"], row["chapter"], row["verse"]),
        ).fetchone()
        next_row = db.execute(
            """
            select id from verses
            where chapter > ? or (chapter = ? and verse > ?)
            order by chapter, verse
            limit 1
            """,
            (row["chapter"], row["chapter"], row["verse"]),
        ).fetchone()
        chapter_count = db.execute(
            "select count(*) as n from verses where chapter = ?",
            (row["chapter"],),
        ).fetchone()["n"]
        if user:
            read = db.execute(
                "select 1 from reads where user_id = ? and verse_id = ?",
                (user["id"], row["id"]),
            ).fetchone()
            data["read"] = bool(read)
    data["prev_id"] = prev_row["id"] if prev_row else None
    data["next_id"] = next_row["id"] if next_row else None
    data["chapter_count"] = chapter_count
    return data


@router.post("/verses/{verse_id}/listen")
def listen_verse(verse_id: int, user=Depends(current_user)):
    lang = user["language"] if user.get("language") == "hi" else "en"
    with get_db() as db:
        row = db.execute(VERSE_SELECT + " where v.id = ?", (verse_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Not found")
    cached = find_cached(row["id"])
    if cached:
        remember(row["id"], cached)
        with get_db() as db:
            row = db.execute(VERSE_SELECT + " where v.id = ?", (row["id"],)).fetchone()
    data = serialize_verse(row, lang)
    if data.get("audio_url"):
        data["audio_pending"] = False
        return data
    data["audio_pending"] = queue_verse_audio(row["id"])
    return data


@router.post("/reads")
def mark_read(body: ReadBody, user=Depends(current_user)):
    with get_db() as db:
        verse = db.execute("select id from verses where id = ?", (body.verse_id,)).fetchone()
        if not verse:
            raise HTTPException(404, "Not found")
        db.execute(
            """
            insert into reads (user_id, verse_id, read_on)
            values (?, ?, ?)
            on conflict (user_id, verse_id, read_on) do nothing
            """,
            (user["id"], body.verse_id, date.today().isoformat()),
        )
        reads_today = db.execute(
            "select count(*) as n from reads where user_id = ? and read_on = ?",
            (user["id"], date.today().isoformat()),
        ).fetchone()["n"]
    return {"ok": True, "reads_today": reads_today, "daily_target": user["daily_target"]}

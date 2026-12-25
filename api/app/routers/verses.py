from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import current_user, optional_user
from app.config import get_settings
from app.db import get_db
from app.services.jobs import enqueue
from app.storage import signed_download_url

router = APIRouter()


class ReadBody(BaseModel):
    verse_id: int


def serialize_verse(row: dict, lang: str = "en") -> dict:
    meaning = row["meaning_hi"] if lang == "hi" and row.get("meaning_hi") else row["meaning_en"]
    example = row.get("example_hi") if lang == "hi" else row.get("example_en")
    audio_path = row.get("audio_hi") if lang == "hi" else row.get("audio_en")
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


def verse_audio_ref(verse_id: int, lang: str) -> str:
    return f"{verse_id}:{lang if lang == 'hi' else 'en'}"


def verse_audio_pending(verse_id: int, lang: str) -> bool:
    with get_db() as db:
        job = db.execute(
            "select status from jobs where kind = ? and ref_id = ?",
            ("generate_verse_audio", verse_audio_ref(verse_id, lang)),
        ).fetchone()
    return bool(job and job["status"] in ("queued", "running"))


def queue_verse_audio(verse_id: int, lang: str, audio_path: str | None) -> bool:
    if audio_path or not get_settings().sarvam_api_key:
        return False
    enqueue("generate_verse_audio", verse_audio_ref(verse_id, lang))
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
    verse["audio_pending"] = verse_audio_pending(row["id"], lang)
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
    data["audio_pending"] = verse_audio_pending(row["id"], lang)
    if user:
        with get_db() as db:
            read = db.execute(
                "select 1 from reads where user_id = ? and verse_id = ?",
                (user["id"], row["id"]),
            ).fetchone()
        data["read"] = bool(read)
    return data


@router.post("/verses/{verse_id}/listen")
def listen_verse(verse_id: int, user=Depends(current_user)):
    lang = user["language"] if user.get("language") == "hi" else "en"
    with get_db() as db:
        row = db.execute(VERSE_SELECT + " where v.id = ?", (verse_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Not found")
    data = serialize_verse(row, lang)
    audio_path = row.get("audio_hi") if lang == "hi" else row.get("audio_en")
    queued = queue_verse_audio(row["id"], lang, audio_path)
    data["audio_pending"] = queued or verse_audio_pending(row["id"], lang)
    return data


@router.post("/reads")
def mark_read(body: ReadBody, user=Depends(current_user)):
    with get_db() as db:
        verse = db.execute("select id from verses where id = ?", (body.verse_id,)).fetchone()
        if not verse:
            raise HTTPException(404, "Not found")
        db.execute(
            """
            insert or ignore into reads (user_id, verse_id, read_on)
            values (?, ?, ?)
            """,
            (user["id"], body.verse_id, date.today().isoformat()),
        )
        reads_today = db.execute(
            "select count(*) as n from reads where user_id = ? and read_on = ?",
            (user["id"], date.today().isoformat()),
        ).fetchone()["n"]
    return {"ok": True, "reads_today": reads_today, "daily_target": user["daily_target"]}

from __future__ import annotations

import json
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.audio_probe import concat_mp3, make_playback_copy
from app.config import get_settings
from app.db import get_db, utcnow
from app.services.sarvam import (
    lang_to_bcp,
    languages_differ,
    sarvam_ready,
    synthesize,
    transcribe_batch,
    translate,
)
from app.storage import exists, get_bytes, local_path, put_bytes


def _next_answer_status(answer: dict) -> str:
    if answer.get("speaker_id"):
        return "ready"
    return "pending_review"


def _save_playback(answer: dict, original: bytes) -> str | None:
    playback_key = answer["original_path"].rsplit(".", 1)[0] + ".playback.m4a"
    if answer.get("playback_path") and exists("family-audio", answer["playback_path"]):
        return answer["playback_path"]

    settings = get_settings()
    made = False
    if settings.is_local:
        src = local_path("family-audio", answer["original_path"])
        dest = local_path("family-audio", playback_key)
        made = make_playback_copy(src, dest)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "original.bin"
            dest = Path(tmp) / "playback.m4a"
            src.write_bytes(original)
            if make_playback_copy(src, dest):
                put_bytes("family-audio", playback_key, dest.read_bytes())
                made = True
    if not made:
        return None
    with get_db() as db:
        db.execute(
            "update answers set playback_path = ? where id = ?",
            (playback_key, answer["id"]),
        )
    return playback_key


def process_answer(answer_id: str) -> None:
    with get_db() as db:
        answer = db.execute("select * from answers where id = ?", (answer_id,)).fetchone()
    if not answer or answer.get("deleted_at"):
        return

    original = get_bytes("family-audio", answer["original_path"])
    _save_playback(answer, original)

    transcript = answer.get("transcript")
    lang = answer.get("lang")
    translation = answer.get("translation")

    if sarvam_ready() and not transcript:
        def remember(job_id: str) -> None:
            with get_db() as db:
                db.execute(
                    "update answers set sarvam_job_id = ? where id = ?",
                    (job_id, answer_id),
                )

        result = transcribe_batch(
            original,
            Path(answer["original_path"]).name,
            job_id=answer.get("sarvam_job_id"),
            remember_job=remember,
        )
        transcript = result.get("transcript")
        lang = result.get("language_code")
        with get_db() as db:
            db.execute(
                """
                update answers
                set transcript = coalesce(?, transcript),
                    lang = coalesce(?, lang),
                    sarvam_job_id = coalesce(?, sarvam_job_id)
                where id = ?
                """,
                (transcript, lang, result.get("job_id"), answer_id),
            )

    if sarvam_ready() and transcript and not translation:
        with get_db() as db:
            question = db.execute(
                "select asked_by from questions where id = ?",
                (answer["question_id"],),
            ).fetchone()
            reader_lang = "en"
            if question and question.get("asked_by"):
                profile = db.execute(
                    "select language from profiles where id = ?",
                    (question["asked_by"],),
                ).fetchone()
                if profile and profile.get("language"):
                    reader_lang = profile["language"]
        target = lang_to_bcp(reader_lang)
        if lang and lang.lower() not in {"unknown", "auto"} and languages_differ(lang, target):
            translation = translate(transcript, lang, target)
            with get_db() as db:
                db.execute(
                    "update answers set translation = ? where id = ?",
                    (translation, answer_id),
                )

    with get_db() as db:
        current = db.execute("select * from answers where id = ?", (answer_id,)).fetchone()
        next_status = current["status"]
        if next_status == "processing":
            next_status = _next_answer_status(current)
        db.execute(
            "update answers set status = ? where id = ?",
            (next_status, answer_id),
        )


def generate_question_audio(question_id: str) -> None:
    if not sarvam_ready():
        return
    with get_db() as db:
        question = db.execute("select * from questions where id = ?", (question_id,)).fetchone()
        if not question:
            return
        if question.get("audio_path") and exists("verse-audio", question["audio_path"]):
            return
        language = "hi"
        if question.get("asked_by"):
            profile = db.execute(
                "select language from profiles where id = ?",
                (question["asked_by"],),
            ).fetchone()
            if profile and profile.get("language"):
                language = profile["language"]
    audio = synthesize(question["body"], lang_to_bcp(language))
    key = f"questions/{question_id}.mp3"
    put_bytes("verse-audio", key, audio)
    with get_db() as db:
        db.execute("update questions set audio_path = ? where id = ?", (key, question_id))


def generate_verse_audio(ref_id: str) -> None:
    if not sarvam_ready():
        return
    if ":" in str(ref_id):
        verse_id_s, lang = str(ref_id).split(":", 1)
    else:
        verse_id_s, lang = str(ref_id), "en"
    verse_id = int(verse_id_s)
    lang = "hi" if lang == "hi" else "en"

    with get_db() as db:
        verse = db.execute("select * from verses where id = ?", (verse_id,)).fetchone()
        content = db.execute(
            "select * from verse_content where verse_id = ? and lang = ?",
            (verse_id, lang),
        ).fetchone()
    if not verse:
        return
    if content and content.get("audio_path") and exists("verse-audio", content["audio_path"]):
        return

    # Speak the Sanskrit in Devanagari. Roman IAST sounds worse on Bulbul.
    parts = [synthesize(verse["sanskrit"], "hi-IN")]
    if lang == "hi":
        meaning = verse.get("meaning_hi") or verse["meaning_en"]
        parts.append(synthesize(meaning, "hi-IN"))
    else:
        parts.append(synthesize(verse["meaning_en"], "en-IN"))
    audio = concat_mp3(parts)
    key = f"verses/{verse['chapter']}-{verse['verse']}-{lang}.mp3"
    put_bytes("verse-audio", key, audio)
    with get_db() as db:
        db.execute(
            """
            insert into verse_content (verse_id, lang, audio_path)
            values (?, ?, ?)
            on conflict(verse_id, lang) do update set audio_path = excluded.audio_path
            """,
            (verse_id, lang, key),
        )


def build_export(export_id: str) -> None:
    with get_db() as db:
        export = db.execute("select * from exports where id = ?", (export_id,)).fetchone()
        if not export:
            return
        family = db.execute("select * from families where id = ?", (export["family_id"],)).fetchone()
        answers = db.execute(
            """
            select a.*, q.verse_id, q.body, v.chapter, v.verse
            from answers a
            join questions q on q.id = a.question_id
            join verses v on v.id = q.verse_id
            where a.family_id = ? and a.deleted_at is null and a.status = 'ready'
            order by v.chapter, v.verse, a.created_at
            """,
            (export["family_id"],),
        ).fetchall()

    safe_family = "".join(ch for ch in family["name"] if ch.isalnum() or ch in "-_ ")[:40] or "family"
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    zip_key = f"{export['family_id']}/{export_id}.zip"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / f"GharKiGita_{safe_family}_{stamp}"
        root.mkdir()
        manifest = {"family": family["name"], "exported_at": utcnow(), "answers": []}
        index_bits = [
            "<!doctype html><meta charset='utf-8'><title>Ghar Ki Gita export</title>",
            f"<h1>{family['name']}</h1><p>This archive is not encrypted. Keep it private.</p>",
        ]
        for answer in answers:
            speaker = "".join(ch for ch in answer["speaker_name"] if ch.isalnum() or ch in "-_ ") or "voice"
            folder = root / f"chapter-{answer['chapter']:02d}" / f"verse-{answer['verse']:03d}"
            folder.mkdir(parents=True, exist_ok=True)
            date = (answer["created_at"] or "")[:10]
            original_name = Path(answer["original_path"]).name
            original_bytes = get_bytes("family-audio", answer["original_path"])
            (folder / f"{date}_{speaker}.original.{original_name.split('.')[-1]}").write_bytes(original_bytes)
            if answer.get("playback_path"):
                try:
                    (folder / f"{date}_{speaker}.m4a").write_bytes(
                        get_bytes("family-audio", answer["playback_path"])
                    )
                except Exception:
                    pass
            text = answer.get("transcript") or ""
            (folder / f"{date}_{speaker}.txt").write_text(text, encoding="utf-8")
            rel = f"chapter-{answer['chapter']:02d}/verse-{answer['verse']:03d}/{date}_{speaker}"
            index_bits.append(f"<h2>{answer['speaker_name']} · {answer['chapter']}.{answer['verse']}</h2>")
            index_bits.append(f"<p>{answer.get('body') or ''}</p>")
            index_bits.append(f"<audio controls src='{rel}.original.{original_name.split('.')[-1]}'></audio>")
            if text:
                index_bits.append(f"<p>{text}</p>")
            manifest["answers"].append(
                {
                    "speaker": answer["speaker_name"],
                    "chapter": answer["chapter"],
                    "verse": answer["verse"],
                    "sha256": answer.get("sha256"),
                    "created_at": answer.get("created_at"),
                }
            )
        (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        (root / "index.html").write_text("\n".join(index_bits), encoding="utf-8")
        zip_path = Path(tmp) / "export.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in root.rglob("*"):
                if file.is_file():
                    zf.write(file, file.relative_to(root.parent))
        put_bytes("exports", zip_key, zip_path.read_bytes())

    expires = (datetime.now(timezone.utc) + timedelta(hours=24)).replace(microsecond=0).isoformat()
    with get_db() as db:
        db.execute(
            "update exports set status = 'ready', zip_path = ?, expires_at = ? where id = ?",
            (zip_key, expires, export_id),
        )

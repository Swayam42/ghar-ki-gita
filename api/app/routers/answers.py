from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.audio_probe import probe_audio
from app.auth import audit, current_user, require_member
from app.config import get_settings
from app.db import get_db, new_id, utcnow
from app.rate_limit import limit
from app.services.jobs import enqueue
from app.services.sarvam import lang_to_bcp, languages_differ, sarvam_ready, translate
from app.storage import get_bytes, sha256_bytes, signed_download_url, signed_upload_url

router = APIRouter()


class AnswerCreate(BaseModel):
    question_id: str
    speaker_name: str = Field(min_length=1, max_length=80)
    content_type: str = "audio/webm"
    consent: bool


def ext_for(content_type: str) -> str:
    mapping = {
        "audio/webm": "webm",
        "audio/webm;codecs=opus": "webm",
        "audio/mp4": "m4a",
        "audio/mpeg": "mp3",
        "audio/ogg": "ogg",
        "audio/wav": "wav",
        "audio/aac": "aac",
    }
    return mapping.get(content_type, "webm")


def answer_object_path(family_id: str, verse_id: int, speaker_name: str, answer_id: str, ext: str) -> str:
    import re

    slug = re.sub(r"[^a-z0-9]+", "-", (speaker_name or "voice").lower()).strip("-") or "voice"
    return f"families/{family_id}/verses/{verse_id}/{slug}/{answer_id}/original.{ext}"


def translation_for(answer: dict, language: str | None) -> str | None:
    lang = "hi" if language == "hi" else "en"
    cached = answer.get("translation_hi") if lang == "hi" else answer.get("translation_en")
    if cached:
        return cached
    spoken = answer.get("lang")
    transcript = answer.get("transcript")
    if transcript and spoken and not languages_differ(spoken, lang):
        return transcript
    return answer.get("translation")


@router.post("/families/{family_id}/answers")
def create_answer(family_id: str, body: AnswerCreate, request: Request, user=Depends(current_user)):
    limit(request, "upload", 30)
    require_member(family_id, user)
    if not body.consent:
        raise HTTPException(400, "Consent is required")
    with get_db() as db:
        question = db.execute(
            "select * from questions where id = ? and family_id = ?",
            (body.question_id, family_id),
        ).fetchone()
    if not question:
        raise HTTPException(404, "Not found")
    answer_id = new_id()
    ext = ext_for(body.content_type)
    path = answer_object_path(family_id, question["verse_id"], body.speaker_name, answer_id, ext)
    with get_db() as db:
        db.execute(
            """
            insert into answers (
              id, question_id, family_id, speaker_name, speaker_id, original_path,
              content_type, status, consent_at, created_at
            ) values (?, ?, ?, ?, ?, ?, ?, 'uploading', ?, ?)
            """,
            (
                answer_id,
                body.question_id,
                family_id,
                body.speaker_name.strip(),
                user["id"],
                path,
                body.content_type,
                utcnow(),
                utcnow(),
            ),
        )
    return {
        "id": answer_id,
        "upload_url": signed_upload_url("family-audio", path),
        "path": path,
        "method": "PUT",
    }


@router.post("/families/{family_id}/answers/{answer_id}/confirm")
def confirm_answer(family_id: str, answer_id: str, request: Request, user=Depends(current_user)):
    limit(request, "upload", 30)
    require_member(family_id, user)
    with get_db() as db:
        answer = db.execute(
            "select * from answers where id = ? and family_id = ?",
            (answer_id, family_id),
        ).fetchone()
    if not answer or answer.get("speaker_id") != user["id"]:
        raise HTTPException(404, "Not found")
    if answer["status"] in ("processing", "pending_review", "ready"):
        return {
            "ok": True,
            "sha256": answer.get("sha256"),
            "duration_s": answer.get("duration_s"),
            "status": answer["status"],
        }
    try:
        data = get_bytes("family-audio", answer["original_path"])
    except Exception as exc:
        raise HTTPException(400, "Recording has not arrived yet") from exc
    if len(data) > get_settings().max_audio_bytes:
        raise HTTPException(400, "Recording is too large")
    try:
        probe = probe_audio(data, answer.get("content_type"))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    duration = probe.get("duration_s")
    if duration and duration > get_settings().max_audio_seconds:
        raise HTTPException(400, "Please keep the recording under 5 minutes")
    digest = sha256_bytes(data)
    with get_db() as db:
        db.execute(
            """
            update answers
            set sha256 = ?, duration_s = ?, status = 'processing'
            where id = ?
            """,
            (digest, duration, answer_id),
        )
    enqueue("process_answer", answer_id)
    return {"ok": True, "sha256": digest, "duration_s": duration, "status": "processing"}


@router.get("/families/{family_id}/answers/{answer_id}/audio")
def answer_audio(family_id: str, answer_id: str, user=Depends(current_user)):
    member = require_member(family_id, user)
    with get_db() as db:
        answer = db.execute(
            "select * from answers where id = ? and family_id = ? and deleted_at is null",
            (answer_id, family_id),
        ).fetchone()
    if not answer:
        raise HTTPException(404, "Not found")
    if answer["status"] != "ready" and member["role"] != "keeper" and answer.get("speaker_id") != user["id"]:
        raise HTTPException(404, "Not found")
    key = answer.get("playback_path") or answer["original_path"]
    return {"url": signed_download_url("family-audio", key)}


@router.post("/families/{family_id}/answers/{answer_id}/translate")
def translate_answer(family_id: str, answer_id: str, user=Depends(current_user)):
    member = require_member(family_id, user)
    language = "hi" if user.get("language") == "hi" else "en"
    with get_db() as db:
        answer = db.execute(
            "select * from answers where id = ? and family_id = ? and deleted_at is null",
            (answer_id, family_id),
        ).fetchone()
    if not answer:
        raise HTTPException(404, "Not found")
    if answer["status"] != "ready" and member["role"] != "keeper" and answer.get("speaker_id") != user["id"]:
        raise HTTPException(404, "Not found")
    existing = translation_for(answer, language)
    if existing:
        return {"translation": existing, "language": language}
    transcript = answer.get("transcript")
    spoken = answer.get("lang")
    if not transcript:
        raise HTTPException(400, "The transcript is still being written")
    if not sarvam_ready():
        raise HTTPException(503, "Translation is not ready")
    text = transcript
    if spoken and languages_differ(spoken, language):
        text = translate(transcript, spoken, lang_to_bcp(language))
    column = "translation_hi" if language == "hi" else "translation_en"
    with get_db() as db:
        db.execute(f"update answers set {column} = ? where id = ?", (text, answer_id))
    return {"translation": text, "language": language}


@router.post("/families/{family_id}/answers/{answer_id}/approve")
def approve_answer(family_id: str, answer_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    with get_db() as db:
        answer = db.execute(
            "select * from answers where id = ? and family_id = ?",
            (answer_id, family_id),
        ).fetchone()
        if not answer:
            raise HTTPException(404, "Not found")
        db.execute(
            """
            update answers
            set status = 'ready', approved_by = ?, approved_at = ?
            where id = ?
            """,
            (user["id"], utcnow(), answer_id),
        )
    audit(family_id, user["id"], "answer.approve")
    return {"ok": True}


@router.post("/families/{family_id}/answers/{answer_id}/reject")
def reject_answer(family_id: str, answer_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    with get_db() as db:
        db.execute(
            "update answers set status = 'rejected' where id = ? and family_id = ?",
            (answer_id, family_id),
        )
    audit(family_id, user["id"], "answer.reject")
    return {"ok": True}


@router.delete("/families/{family_id}/answers/{answer_id}")
def delete_answer(family_id: str, answer_id: str, user=Depends(current_user)):
    member = require_member(family_id, user)
    with get_db() as db:
        answer = db.execute(
            "select * from answers where id = ? and family_id = ?",
            (answer_id, family_id),
        ).fetchone()
        if not answer:
            raise HTTPException(404, "Not found")
        if member["role"] != "keeper" and answer.get("speaker_id") != user["id"]:
            raise HTTPException(404, "Not found")
        db.execute("update answers set deleted_at = ? where id = ?", (utcnow(), answer_id))
    audit(family_id, user["id"], "answer.delete")
    return {"ok": True}

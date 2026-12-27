from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.audio_probe import probe_audio
from app.auth import create_local_token, current_elder, hash_token
from app.config import get_settings
from app.db import get_db, is_expired, new_id, utcnow
from app.rate_limit import limit
from app.services.jobs import enqueue
from app.storage import get_bytes, sha256_bytes, signed_download_url, signed_upload_url

router = APIRouter()


class ElderSession(BaseModel):
    token: str


class ElderAnswer(BaseModel):
    speaker_name: str = Field(min_length=1, max_length=80)
    content_type: str = "audio/webm"
    consent: bool


def load_invite(token: str) -> dict:
    with get_db() as db:
        invite = db.execute(
            "select * from invites where token_hash = ?",
            (hash_token(token),),
        ).fetchone()
    if (
        not invite
        or invite["kind"] != "elder"
        or invite.get("revoked_at")
        or is_expired(invite["expires_at"])
        or invite["uses"] >= invite["max_uses"]
    ):
        raise HTTPException(404, "This link is no longer valid")
    return invite


@router.post("/elder/session")
def elder_session(body: ElderSession, request: Request):
    limit(request, "elder", 30)
    invite = load_invite(body.token)
    with get_db() as db:
        question = db.execute(
            """
            select q.*, v.chapter, v.verse, v.sanskrit, v.meaning_en, v.meaning_hi, f.name as family_name
            from questions q
            join verses v on v.id = q.verse_id
            join families f on f.id = q.family_id
            where q.id = ? and q.family_id = ?
            """,
            (invite["question_id"], invite["family_id"]),
        ).fetchone()
    if not question:
        raise HTTPException(404, "This link is no longer valid")
    audio_url = None
    if question.get("audio_path"):
        audio_url = signed_download_url("verse-audio", question["audio_path"])
    session = create_local_token(
        str(invite["id"]),
        kind="elder",
        extra={
            "invite_id": str(invite["id"]),
            "family_id": str(invite["family_id"]),
            "question_id": str(invite["question_id"]),
        },
    )
    return {
        "token": session,
        "family_name": question["family_name"],
        "question": question["body"],
        "question_audio_url": audio_url,
        "chapter": question["chapter"],
        "verse": question["verse"],
        "sanskrit": question["sanskrit"],
        "meaning": question["meaning_en"],
    }


@router.post("/elder/answer")
def elder_answer(body: ElderAnswer, request: Request, elder=Depends(current_elder)):
    limit(request, "upload", 20)
    if not body.consent:
        raise HTTPException(400, "Consent is required")
    answer_id = new_id()
    ext = "webm" if "webm" in body.content_type else "m4a" if "mp4" in body.content_type else "webm"
    with get_db() as db:
        question = db.execute(
            "select verse_id from questions where id = ? and family_id = ?",
            (elder["question_id"], elder["family_id"]),
        ).fetchone()
    if not question:
        raise HTTPException(404, "Not found")
    from app.routers.answers import answer_object_path

    path = answer_object_path(
        elder["family_id"],
        question["verse_id"],
        body.speaker_name,
        answer_id,
        ext,
    )
    with get_db() as db:
        db.execute(
            """
            insert into answers (
              id, question_id, family_id, speaker_name, speaker_id, original_path,
              content_type, status, consent_at, created_at
            ) values (?, ?, ?, ?, null, ?, ?, 'uploading', ?, ?)
            """,
            (
                answer_id,
                elder["question_id"],
                elder["family_id"],
                body.speaker_name.strip(),
                path,
                body.content_type,
                utcnow(),
                utcnow(),
            ),
        )
    return {
        "id": answer_id,
        "upload_url": signed_upload_url("family-audio", path),
        "method": "PUT",
    }


@router.post("/elder/answer/{answer_id}/confirm")
def elder_confirm(answer_id: str, elder=Depends(current_elder)):
    with get_db() as db:
        answer = db.execute(
            "select * from answers where id = ? and family_id = ? and question_id = ?",
            (answer_id, elder["family_id"], elder["question_id"]),
        ).fetchone()
        invite = db.execute("select * from invites where id = ?", (elder["invite_id"],)).fetchone()
    if not answer:
        raise HTTPException(404, "Not found")
    if answer["status"] in ("processing", "pending_review", "ready"):
        return {"ok": True, "status": answer["status"]}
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
        if invite and answer["status"] == "uploading":
            db.execute("update invites set uses = uses + 1 where id = ?", (invite["id"],))
    enqueue("process_answer", answer_id)
    return {"ok": True, "status": "processing"}

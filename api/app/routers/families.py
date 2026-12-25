from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.auth import audit, current_user, hash_token, require_adult, require_member
from app.db import get_db, new_id, utcnow
from app.rate_limit import limit
from app.services.jobs import enqueue
from app.services.sarvam import sarvam_ready
from app.storage import signed_download_url

router = APIRouter()


class FamilyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class JoinBody(BaseModel):
    token: str
    slug: str | None = None


class QuestionBody(BaseModel):
    verse_id: int
    body: str = Field(min_length=1, max_length=500)


class InviteBody(BaseModel):
    kind: str = "member"
    question_id: str | None = None


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "family"


def family_or_404(family_id: str) -> dict:
    with get_db() as db:
        row = db.execute("select * from families where id = ?", (family_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Not found")
    return row


@router.post("/families")
def create_family(body: FamilyCreate, user=Depends(current_user)):
    require_adult(user)
    family_id = new_id()
    base = slugify(body.name)
    slug = base
    with get_db() as db:
        n = 1
        while db.execute("select 1 from families where slug = ?", (slug,)).fetchone():
            n += 1
            slug = f"{base}-{n}"
        db.execute(
            "insert into families (id, name, slug, created_by, created_at) values (?, ?, ?, ?, ?)",
            (family_id, body.name.strip(), slug, user["id"], utcnow()),
        )
        db.execute(
            """
            insert into memberships (family_id, user_id, role, status, created_at)
            values (?, ?, 'keeper', 'active', ?)
            """,
            (family_id, user["id"], utcnow()),
        )
    audit(family_id, user["id"], "family.create")
    return {"id": family_id, "name": body.name.strip(), "slug": slug, "role": "keeper"}


@router.get("/families")
def list_families(user=Depends(current_user)):
    with get_db() as db:
        return db.execute(
            """
            select f.*, m.role, m.status
            from families f
            join memberships m on m.family_id = f.id
            where m.user_id = ? and m.status != 'removed'
            """,
            (user["id"],),
        ).fetchall()


@router.get("/families/{family_id}")
def get_family(family_id: str, user=Depends(current_user)):
    member = require_member(family_id, user)
    family = family_or_404(family_id)
    with get_db() as db:
        members = db.execute(
            """
            select m.user_id, m.role, m.status, p.display_name, p.avatar_preset
            from memberships m join profiles p on p.id = m.user_id
            where m.family_id = ? and m.status != 'removed'
            order by m.created_at
            """,
            (family_id,),
        ).fetchall()
        invites = []
        if member["role"] == "keeper":
            invites = db.execute(
                """
                select id, kind, question_id, expires_at, revoked_at, uses, max_uses, created_at
                from invites where family_id = ? order by created_at desc
                """,
                (family_id,),
            ).fetchall()
    return {**family, "role": member["role"], "members": members, "invites": invites}


@router.post("/families/{family_id}/invites")
def create_invite(family_id: str, body: InviteBody, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",) if body.kind == "member" else ("keeper", "member"))
    if body.kind not in ("member", "elder"):
        raise HTTPException(400, "Unknown invite")
    if body.kind == "member":
        require_member(family_id, user, ("keeper",))
    family = family_or_404(family_id)
    token = secrets.token_urlsafe(32)
    invite_id = new_id()
    hours = 24 * 7 if body.kind == "member" else 48
    expires = (datetime.now(timezone.utc) + timedelta(hours=hours)).replace(microsecond=0).isoformat()
    max_uses = 20 if body.kind == "member" else 1
    if body.kind == "elder":
        if not body.question_id:
            raise HTTPException(400, "Elder invite needs a question")
        with get_db() as db:
            question = db.execute(
                "select id from questions where id = ? and family_id = ?",
                (body.question_id, family_id),
            ).fetchone()
        if not question:
            raise HTTPException(404, "Not found")
    with get_db() as db:
        db.execute(
            """
            insert into invites (
              id, family_id, question_id, kind, token_hash, created_by,
              uses, max_uses, expires_at, created_at
            ) values (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
            """,
            (
                invite_id,
                family_id,
                body.question_id,
                body.kind,
                hash_token(token),
                user["id"],
                max_uses,
                expires,
                utcnow(),
            ),
        )
    audit(family_id, user["id"], f"invite.{body.kind}")
    path = (
        f"/elder#{token}"
        if body.kind == "elder"
        else f"/join/{family['slug']}#{token}"
    )
    return {"id": invite_id, "token": token, "path": path, "expires_at": expires, "kind": body.kind}


@router.delete("/families/{family_id}/invites/{invite_id}")
def revoke_invite(family_id: str, invite_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    with get_db() as db:
        db.execute(
            "update invites set revoked_at = ? where id = ? and family_id = ?",
            (utcnow(), invite_id, family_id),
        )
    audit(family_id, user["id"], "invite.revoke")
    return {"ok": True}


@router.post("/join")
def join_family(body: JoinBody, request: Request, user=Depends(current_user)):
    limit(request, "join", 20)
    require_adult(user)
    token_hash = hash_token(body.token)
    with get_db() as db:
        invite = db.execute("select * from invites where token_hash = ?", (token_hash,)).fetchone()
        if (
            not invite
            or invite["kind"] != "member"
            or invite.get("revoked_at")
            or invite["expires_at"] < utcnow()
            or invite["uses"] >= invite["max_uses"]
        ):
            raise HTTPException(404, "This invite is no longer valid")
        existing = db.execute(
            "select * from memberships where family_id = ? and user_id = ?",
            (invite["family_id"], user["id"]),
        ).fetchone()
        family = db.execute("select * from families where id = ?", (invite["family_id"],)).fetchone()
        if body.slug and family and body.slug != family["slug"]:
            raise HTTPException(404, "This invite is no longer valid")
        if existing and existing["status"] == "active":
            return {"family_id": family["id"], "status": "active", "name": family["name"]}
        if existing:
            db.execute(
                "update memberships set status = 'pending', role = 'member' where family_id = ? and user_id = ?",
                (invite["family_id"], user["id"]),
            )
        else:
            db.execute(
                """
                insert into memberships (family_id, user_id, role, status, created_at)
                values (?, ?, 'member', 'pending', ?)
                """,
                (invite["family_id"], user["id"], utcnow()),
            )
        db.execute("update invites set uses = uses + 1 where id = ?", (invite["id"],))
        family = db.execute("select * from families where id = ?", (invite["family_id"],)).fetchone()
    audit(invite["family_id"], user["id"], "member.join")
    return {"family_id": family["id"], "status": "pending", "name": family["name"]}


@router.post("/families/{family_id}/members/{user_id}")
def approve_member(family_id: str, user_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    with get_db() as db:
        row = db.execute(
            "select * from memberships where family_id = ? and user_id = ?",
            (family_id, user_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Not found")
        db.execute(
            "update memberships set status = 'active' where family_id = ? and user_id = ?",
            (family_id, user_id),
        )
    audit(family_id, user["id"], "member.approve")
    return {"ok": True}


@router.delete("/families/{family_id}/members/{user_id}")
def remove_member(family_id: str, user_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    if user_id == user["id"]:
        raise HTTPException(400, "The keeper cannot remove themselves")
    with get_db() as db:
        db.execute(
            "update memberships set status = 'removed' where family_id = ? and user_id = ?",
            (family_id, user_id),
        )
    audit(family_id, user["id"], "member.remove")
    return {"ok": True}


@router.post("/families/{family_id}/questions")
def ask_question(family_id: str, body: QuestionBody, user=Depends(current_user)):
    require_member(family_id, user)
    question_id = new_id()
    with get_db() as db:
        verse = db.execute("select id from verses where id = ?", (body.verse_id,)).fetchone()
        if not verse:
            raise HTTPException(404, "Not found")
        db.execute(
            """
            insert into questions (id, family_id, verse_id, asked_by, body, created_at)
            values (?, ?, ?, ?, ?, ?)
            """,
            (question_id, family_id, body.verse_id, user["id"], body.body.strip(), utcnow()),
        )
    if sarvam_ready():
        enqueue("generate_question_audio", question_id)
    return {"id": question_id, "body": body.body.strip(), "verse_id": body.verse_id}


@router.get("/families/{family_id}/memories")
def memories(family_id: str, user=Depends(current_user)):
    member = require_member(family_id, user)
    with get_db() as db:
        questions = db.execute(
            """
            select q.*, v.chapter, v.verse, v.sanskrit, p.display_name as asked_by_name
            from questions q
            join verses v on v.id = q.verse_id
            left join profiles p on p.id = q.asked_by
            where q.family_id = ?
            order by q.created_at desc
            """,
            (family_id,),
        ).fetchall()
        answers = db.execute(
            """
            select a.*, p.avatar_preset
            from answers a
            left join profiles p on p.id = a.speaker_id
            where a.family_id = ? and a.deleted_at is null
            order by a.created_at desc
            """,
            (family_id,),
        ).fetchall()
    visible = []
    for answer in answers:
        if answer["status"] == "ready" or (
            member["role"] == "keeper" and answer["status"] in ("pending_review", "processing", "failed")
        ) or answer.get("speaker_id") == user["id"]:
            item = dict(answer)
            play_key = answer.get("playback_path") or answer.get("original_path")
            if play_key and answer["status"] in ("ready", "pending_review", "processing"):
                item["audio_url"] = signed_download_url("family-audio", play_key)
            visible.append(item)
    grouped = []
    for question in questions:
        q_answers = [a for a in visible if a["question_id"] == question["id"]]
        audio_url = None
        if question.get("audio_path"):
            audio_url = signed_download_url("verse-audio", question["audio_path"])
        grouped.append({**question, "audio_url": audio_url, "answers": q_answers})
    return grouped


@router.post("/families/{family_id}/exports")
def create_export(family_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    export_id = new_id()
    with get_db() as db:
        db.execute(
            """
            insert into exports (id, family_id, requested_by, status, created_at)
            values (?, ?, ?, 'queued', ?)
            """,
            (export_id, family_id, user["id"], utcnow()),
        )
    enqueue("build_export", export_id)
    audit(family_id, user["id"], "export.create")
    return {"id": export_id, "status": "queued"}


@router.get("/families/{family_id}/exports/{export_id}")
def get_export(family_id: str, export_id: str, user=Depends(current_user)):
    require_member(family_id, user, ("keeper",))
    with get_db() as db:
        row = db.execute(
            "select * from exports where id = ? and family_id = ?",
            (export_id, family_id),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Not found")
    url = signed_download_url("exports", row["zip_path"]) if row.get("zip_path") else None
    return {**row, "download_url": url}

from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.auth import audit, current_user, hash_token, member_is_here, require_adult, require_member
from app.db import get_db, is_expired, new_id, utcnow
from app.rate_limit import limit
from app.security import hash_secret, new_code, seal, unseal
from app.routers.answers import translation_for
from app.services.jobs import enqueue
from app.services.sarvam import sarvam_ready
from app.storage import signed_download_url

router = APIRouter()


class FamilyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class JoinBody(BaseModel):
    token: str | None = None
    code: str | None = None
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


FAMILY_PUBLIC = "id, name, slug, created_by, created_at"


def family_or_404(family_id: str) -> dict:
    with get_db() as db:
        row = db.execute("select * from families where id = ?", (family_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Not found")
    return row


def public_family(row: dict) -> dict:
    return {key: row[key] for key in ("id", "name", "slug", "created_by", "created_at") if key in row}


def assign_join_code(family_id: str) -> str:
    with get_db() as db:
        for _ in range(8):
            code = new_code()
            digest = hash_secret(code)
            taken = db.execute(
                "select 1 from families where join_code_hash = ?",
                (digest,),
            ).fetchone()
            if taken:
                continue
            db.execute(
                "update families set join_code_hash = ?, join_code_sealed = ? where id = ?",
                (digest, seal(code), family_id),
            )
            return code
    raise HTTPException(500, "Could not make a family code")


def keeper_join_code(family: dict) -> str:
    code = unseal(family.get("join_code_sealed"))
    if code:
        return code
    return assign_join_code(family["id"])


def membership_result(family: dict, status: str) -> dict:
    return {"family_id": family["id"], "status": status, "name": family["name"]}


def write_membership(db, family: dict, user: dict, status: str) -> dict:
    existing = db.execute(
        "select * from memberships where family_id = ? and user_id = ?",
        (family["id"], user["id"]),
    ).fetchone()
    if existing and existing["status"] == "active":
        return membership_result(family, "active")
    if existing and existing["status"] == "removed" and status == "active":
        status = "pending"
    if existing:
        db.execute(
            "update memberships set status = ?, role = 'member' where family_id = ? and user_id = ?",
            (status, family["id"], user["id"]),
        )
    else:
        db.execute(
            """
            insert into memberships (family_id, user_id, role, status, created_at)
            values (?, ?, 'member', ?, ?)
            """,
            (family["id"], user["id"], status, utcnow()),
        )
    return membership_result(family, status)


def request_membership(family: dict, user: dict) -> dict:
    with get_db() as db:
        return write_membership(db, family, user, "pending")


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
    join_code = assign_join_code(family_id)
    audit(family_id, user["id"], "family.create")
    return {
        "id": family_id,
        "name": body.name.strip(),
        "slug": slug,
        "role": "keeper",
        "join_code": join_code,
    }


@router.get("/families")
def list_families(user=Depends(current_user)):
    with get_db() as db:
        return db.execute(
            """
            select f.id, f.name, f.slug, f.created_by, f.created_at, m.role, m.status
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
            select m.user_id, m.role, m.status, p.display_name, p.avatar_preset, p.last_seen_at
            from memberships m join profiles p on p.id = m.user_id
            where m.family_id = ? and m.status != 'removed'
            order by m.created_at
            """,
            (family_id,),
        ).fetchall()
        members = [
            {
                "user_id": row["user_id"],
                "role": row["role"],
                "status": row["status"],
                "display_name": row["display_name"],
                "avatar_preset": row["avatar_preset"],
                "here": row["status"] == "active" and member_is_here(row.get("last_seen_at")),
            }
            for row in members
        ]
        invites = []
        if member["role"] == "keeper":
            invites = db.execute(
                """
                select id, kind, question_id, expires_at, revoked_at, uses, max_uses, created_at
                from invites where family_id = ? order by created_at desc
                """,
                (family_id,),
            ).fetchall()
    payload = {**public_family(family), "role": member["role"], "members": members, "invites": invites}
    if member["role"] == "keeper":
        payload["join_code"] = keeper_join_code(family)
    return payload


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


@router.post("/families/{family_id}/join-code")
def rotate_join_code(family_id: str, request: Request, user=Depends(current_user)):
    limit(request, "join-code", 5)
    require_member(family_id, user, ("keeper",))
    code = assign_join_code(family_id)
    audit(family_id, user["id"], "family.code.rotate")
    return {"join_code": code}


@router.post("/join")
def join_family(body: JoinBody, request: Request, user=Depends(current_user)):
    limit(request, "join", 8, 600)
    require_adult(user)
    if body.code:
        digest = hash_secret(body.code)
        with get_db() as db:
            family = db.execute(
                "select * from families where join_code_hash = ?",
                (digest,),
            ).fetchone()
        if not family:
            raise HTTPException(404, "That family code did not match")
        result = request_membership(family, user)
        audit(family["id"], user["id"], "member.join.code")
        return result
    token = (body.token or "").strip()
    if not token:
        raise HTTPException(400, "Open the join link, or enter a family code")
    if len(token) < 20 or len(token) > 128:
        raise HTTPException(404, "This invite is no longer valid")
    token_hash = hash_token(token)
    now = utcnow()
    with get_db() as db:
        invite = db.execute("select * from invites where token_hash = ?", (token_hash,)).fetchone()
        if (
            not invite
            or invite["kind"] != "member"
            or invite.get("revoked_at")
            or is_expired(invite["expires_at"])
            or invite["uses"] >= invite["max_uses"]
        ):
            raise HTTPException(404, "This invite is no longer valid")
        family = db.execute("select * from families where id = ?", (invite["family_id"],)).fetchone()
        if not family or (body.slug and body.slug != family["slug"]):
            raise HTTPException(404, "This invite is no longer valid")
        already = db.execute(
            "select status from memberships where family_id = ? and user_id = ?",
            (invite["family_id"], user["id"]),
        ).fetchone()
        if already and already["status"] == "active":
            return membership_result(family, "active")
        consumed = db.execute(
            """
            update invites
            set uses = uses + 1
            where id = ?
              and kind = 'member'
              and revoked_at is null
              and expires_at >= ?
              and uses < max_uses
            """,
            (invite["id"], now),
        )
        if consumed.rowcount != 1:
            raise HTTPException(404, "This invite is no longer valid")
        result = write_membership(db, family, user, "active")
    audit(invite["family_id"], user["id"], "member.join")
    return result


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
            item["translation"] = translation_for(answer, user.get("language"))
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

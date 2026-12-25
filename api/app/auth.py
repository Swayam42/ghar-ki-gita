from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException

from app.config import get_settings
from app.db import get_db, new_id, utcnow

ALGORITHM = "HS256"


def hash_token(token: str) -> str:
    import hashlib

    return hashlib.sha256(token.encode()).hexdigest()


def create_local_token(user_id: str, kind: str = "user", extra: dict | None = None) -> str:
    settings = get_settings()
    payload = {
        "sub": user_id,
        "kind": kind,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "iat": datetime.now(timezone.utc),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.app_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    settings = get_settings()
    if settings.is_local or not settings.supabase_jwt_secret:
        try:
            return jwt.decode(token, settings.app_secret, algorithms=[ALGORITHM])
        except jwt.PyJWTError as exc:
            raise HTTPException(401, "Sign in again") from exc

    try:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError:
        try:
            return jwt.decode(
                token,
                settings.app_secret,
                algorithms=[ALGORITHM],
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(401, "Sign in again") from exc


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Sign in again")
    return authorization.split(" ", 1)[1].strip()


def ensure_profile(user_id: str, display_name: str | None = None) -> dict:
    with get_db() as db:
        row = db.execute("select * from profiles where id = ?", (user_id,)).fetchone()
        if row:
            return row
        name = display_name or "Family member"
        db.execute(
            """
            insert into profiles (
              id, display_name, avatar_kind, avatar_preset, language,
              daily_target, timezone, created_at
            ) values (?, ?, 'preset', 'lotus', 'en', 3, 'Asia/Kolkata', ?)
            """,
            (user_id, name, utcnow()),
        )
        return db.execute("select * from profiles where id = ?", (user_id,)).fetchone()


def current_user(authorization: Annotated[str | None, Header()] = None) -> dict:
    token = _bearer(authorization)
    payload = decode_token(token)
    if payload.get("kind") == "elder":
        raise HTTPException(401, "Sign in again")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(401, "Sign in again")
    profile = ensure_profile(user_id, payload.get("name"))
    profile["token_payload"] = payload
    return profile


def optional_user(authorization: Annotated[str | None, Header()] = None) -> dict | None:
    if not authorization:
        return None
    try:
        return current_user(authorization)
    except HTTPException:
        return None


def current_elder(authorization: Annotated[str | None, Header()] = None) -> dict:
    token = _bearer(authorization)
    payload = decode_token(token)
    if payload.get("kind") != "elder":
        raise HTTPException(401, "This link is not valid")
    return payload


def require_adult(user: dict) -> None:
    if not user.get("adult_confirmed_at"):
        raise HTTPException(403, "Confirm you are 18 or older")


def membership(family_id: str, user_id: str) -> dict | None:
    with get_db() as db:
        return db.execute(
            """
            select * from memberships
            where family_id = ? and user_id = ? and status = 'active'
            """,
            (family_id, user_id),
        ).fetchone()


def require_member(family_id: str, user: dict, roles: tuple[str, ...] = ("keeper", "member")) -> dict:
    row = membership(family_id, user["id"])
    if not row or row["role"] not in roles:
        raise HTTPException(404, "Not found")
    return row


def audit(family_id: str | None, actor_id: str | None, action: str) -> None:
    with get_db() as db:
        db.execute(
            "insert into audit_log (family_id, actor_id, action, at) values (?, ?, ?, ?)",
            (family_id, actor_id, action, utcnow()),
        )


def create_demo_user(display_name: str) -> dict:
    user_id = new_id()
    with get_db() as db:
        db.execute(
            """
            insert into profiles (
              id, display_name, avatar_kind, avatar_preset, language,
              daily_target, timezone, adult_confirmed_at, created_at
            ) values (?, ?, 'preset', 'lotus', 'en', 3, 'Asia/Kolkata', ?, ?)
            """,
            (user_id, display_name, utcnow(), utcnow()),
        )
        profile = db.execute("select * from profiles where id = ?", (user_id,)).fetchone()
    token = create_local_token(user_id, extra={"name": display_name})
    return {"token": token, "profile": profile}

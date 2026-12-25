from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException

from app.config import get_settings
from app.db import get_db, new_id, utcnow
from app.security import codes_match, hash_secret, new_code

ALGORITHM = "HS256"
_jwks_client: jwt.PyJWKClient | None = None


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


def _jwks() -> jwt.PyJWKClient:
    global _jwks_client
    settings = get_settings()
    if _jwks_client is None:
        url = settings.supabase_url.rstrip("/") + "/auth/v1/.well-known/jwks.json"
        _jwks_client = jwt.PyJWKClient(url, cache_keys=True, lifespan=600)
    return _jwks_client


def _verify_with_auth_server(token: str) -> dict:
    import httpx

    settings = get_settings()
    response = httpx.get(
        f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
        headers={
            "Authorization": f"Bearer {token}",
            "apikey": settings.supabase_anon_key,
        },
        timeout=10,
    )
    if response.status_code != 200:
        raise HTTPException(401, "Sign in again")
    data = response.json()
    meta = data.get("user_metadata") or {}
    return {
        "sub": data.get("id"),
        "email": data.get("email"),
        "name": meta.get("full_name") or meta.get("name"),
        "role": "authenticated",
    }


def _decode_supabase(token: str) -> dict:
    settings = get_settings()
    issuer = settings.supabase_url.rstrip("/") + "/auth/v1"
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Sign in again") from exc
    alg = header.get("alg") or ""
    try:
        if alg == "HS256":
            if settings.supabase_jwt_secret:
                return jwt.decode(
                    token,
                    settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                    issuer=issuer,
                )
            return _verify_with_auth_server(token)
        signing_key = _jwks().get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256", "EdDSA"],
            audience="authenticated",
            issuer=issuer,
        )
    except HTTPException:
        raise
    except Exception:
        return _verify_with_auth_server(token)
    meta = payload.get("user_metadata") or {}
    if not payload.get("name"):
        payload["name"] = meta.get("full_name") or meta.get("name")
    return payload


def decode_token(token: str) -> dict:
    settings = get_settings()
    if settings.is_local:
        try:
            return jwt.decode(token, settings.app_secret, algorithms=[ALGORITHM])
        except jwt.PyJWTError as exc:
            raise HTTPException(401, "Sign in again") from exc

    try:
        return _decode_supabase(token)
    except HTTPException:
        try:
            payload = jwt.decode(token, settings.app_secret, algorithms=[ALGORITHM])
        except jwt.PyJWTError as exc:
            raise HTTPException(401, "Sign in again") from exc
        if payload.get("kind") == "elder":
            return payload
        raise HTTPException(401, "Sign in again")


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


def public_profile(profile: dict) -> dict:
    return {k: v for k, v in profile.items() if k not in ("token_payload", "login_code_hash")}


def create_local_account(display_name: str, language: str = "en") -> dict:
    user_id = new_id()
    login_code = new_code()
    lang = language if language in ("en", "hi") else "en"
    with get_db() as db:
        db.execute(
            """
            insert into profiles (
              id, display_name, avatar_kind, avatar_preset, language,
              daily_target, timezone, adult_confirmed_at, login_code_hash, created_at
            ) values (?, ?, 'preset', 'lotus', ?, 3, 'Asia/Kolkata', ?, ?, ?)
            """,
            (user_id, display_name, lang, utcnow(), hash_secret(login_code), utcnow()),
        )
        profile = db.execute("select * from profiles where id = ?", (user_id,)).fetchone()
    token = create_local_token(user_id, extra={"name": display_name})
    audit(None, user_id, "auth.signup")
    return {"token": token, "profile": public_profile(profile), "login_code": login_code}


def login_local_account(display_name: str, login_code: str | None) -> dict:
    name = display_name.strip()
    with get_db() as db:
        rows = db.execute(
            "select * from profiles where lower(display_name) = lower(?)",
            (name,),
        ).fetchall()
    if not rows:
        raise HTTPException(401, "No account with that name. Sign up first.")

    matched = None
    if login_code:
        for row in rows:
            if codes_match(login_code, row.get("login_code_hash")):
                matched = row
                break
        if not matched:
            raise HTTPException(401, "That return code does not match this name.")
    else:
        open_rows = [row for row in rows if not row.get("login_code_hash")]
        if len(open_rows) == 1 and len(rows) == 1:
            matched = open_rows[0]
        else:
            raise HTTPException(401, "Enter the return code from when you signed up.")

    issued = None
    if not matched.get("login_code_hash"):
        issued = new_code()
        with get_db() as db:
            db.execute(
                "update profiles set login_code_hash = ? where id = ?",
                (hash_secret(issued), matched["id"]),
            )
            matched = db.execute("select * from profiles where id = ?", (matched["id"],)).fetchone()

    token = create_local_token(matched["id"], extra={"name": matched["display_name"]})
    audit(None, matched["id"], "auth.login")
    payload = {"token": token, "profile": public_profile(matched)}
    if issued:
        payload["login_code"] = issued
    return payload


def create_demo_user(display_name: str) -> dict:
    created = create_local_account(display_name)
    return {"token": created["token"], "profile": created["profile"]}

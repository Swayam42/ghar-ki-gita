from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.auth import (
    create_local_account,
    current_user,
    ensure_profile,
    login_local_account,
    public_profile,
    set_login_details,
    upgrade_local_account,
)
from app.config import get_settings
from app.db import get_db, utcnow
from app.rate_limit import limit

router = APIRouter()


class SignupBody(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    language: str = "en"
    adult_confirmed: bool = False


class LoginBody(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=128)


class UpgradeBody(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    login_code: str = Field(min_length=4, max_length=16)
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class CredentialsBody(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class DemoLogin(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    language: str | None = None
    daily_target: int | None = Field(default=None, ge=1, le=50)
    avatar_preset: str | None = None
    adult_confirmed: bool | None = None
    timezone: str | None = None


def _google_ready() -> bool:
    settings = get_settings()
    return bool(settings.supabase_url and settings.supabase_anon_key and not settings.is_local)


@router.get("/auth/config")
def auth_config():
    settings = get_settings()
    google = _google_ready()
    return {
        "mode": "local" if settings.is_local else "production",
        "google": google,
        "supabase_url": settings.supabase_url if google else None,
        "supabase_anon_key": settings.supabase_anon_key if google else None,
    }


@router.post("/auth/signup")
def signup(body: SignupBody, request: Request):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    limit(request, "signup", 8, 600)
    if not body.adult_confirmed:
        raise HTTPException(400, "Confirm you are 18 or older")
    name = body.display_name.strip()
    if not name:
        raise HTTPException(400, "Enter your name")
    return create_local_account(name, body.language, body.email, body.password)


@router.post("/auth/login")
def login(body: LoginBody, request: Request):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    limit(request, "login", 8, 600)
    return login_local_account(body.email, body.password)


@router.post("/auth/upgrade")
def upgrade(body: UpgradeBody, request: Request):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    limit(request, "upgrade", 5, 600)
    return upgrade_local_account(body.display_name, body.login_code, body.email, body.password)


@router.post("/me/login-details")
def login_details(body: CredentialsBody, user=Depends(current_user)):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    return set_login_details(user, body.email, body.password)


@router.post("/auth/demo")
def demo_login(body: DemoLogin, request: Request):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    limit(request, "demo", 40, 60)
    from app.auth import create_demo_user

    return create_demo_user(body.display_name.strip())


@router.get("/me")
def get_me(user=Depends(current_user)):
    with get_db() as db:
        memberships = db.execute(
            """
            select m.family_id, m.user_id, m.role, m.status, m.created_at,
                   f.name as family_name, f.slug
            from memberships m
            join families f on f.id = m.family_id
            where m.user_id = ? and m.status != 'removed'
            """,
            (user["id"],),
        ).fetchall()
        today = db.execute(
            "select count(*) as n from reads where user_id = ? and read_on = ?",
            (user["id"], date.today().isoformat()),
        ).fetchone()
        total = db.execute(
            "select count(distinct verse_id) as n from reads where user_id = ?",
            (user["id"],),
        ).fetchone()
        days = {
            str(row["read_on"])[:10]
            for row in db.execute(
                "select distinct read_on from reads where user_id = ?",
                (user["id"],),
            ).fetchall()
            if row["read_on"]
        }
    streak = 0
    cursor = date.today()
    if cursor.isoformat() not in days:
        cursor = cursor - timedelta(days=1)
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return {
        "profile": public_profile(user),
        "memberships": memberships,
        "reads_today": today["n"] if today else 0,
        "verses_read": total["n"] if total else 0,
        "streak": streak,
        "mode": "local" if get_settings().is_local else "production",
    }


@router.patch("/me")
def patch_me(body: ProfilePatch, user=Depends(current_user)):
    fields = []
    values = []
    data = body.model_dump(exclude_unset=True)
    if data.get("adult_confirmed"):
        fields.append("adult_confirmed_at = ?")
        values.append(utcnow())
        data.pop("adult_confirmed")
    for key in ("display_name", "language", "daily_target", "avatar_preset", "timezone"):
        if key in data and data[key] is not None:
            fields.append(f"{key} = ?")
            values.append(data[key])
    if fields:
        values.append(user["id"])
        with get_db() as db:
            db.execute(f"update profiles set {', '.join(fields)} where id = ?", values)
    return get_me(ensure_profile(user["id"]))

from datetime import date, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.auth import create_demo_user, current_user, ensure_profile
from app.config import get_settings
from app.db import get_db, utcnow
from fastapi import Depends

router = APIRouter()


class DemoLogin(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    language: str | None = None
    daily_target: int | None = Field(default=None, ge=1, le=50)
    avatar_preset: str | None = None
    adult_confirmed: bool | None = None
    timezone: str | None = None


@router.post("/auth/demo")
def demo_login(body: DemoLogin):
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    return create_demo_user(body.display_name.strip())


@router.get("/me")
def get_me(user=Depends(current_user)):
    with get_db() as db:
        memberships = db.execute(
            """
            select m.*, f.name as family_name, f.slug
            from memberships m
            join families f on f.id = m.family_id
            where m.user_id = ? and m.status != 'removed'
            """,
            (user["id"],),
        ).fetchall()
        today = db.execute(
            "select count(*) as n from reads where user_id = ? and read_on = date('now')",
            (user["id"],),
        ).fetchone()
        total = db.execute(
            "select count(distinct verse_id) as n from reads where user_id = ?",
            (user["id"],),
        ).fetchone()
        days = {
            (row["read_on"] or "")[:10]
            for row in db.execute(
                "select distinct read_on from reads where user_id = ?",
                (user["id"],),
            ).fetchall()
        }
    streak = 0
    cursor = date.today()
    if cursor.isoformat() not in days:
        cursor = cursor - timedelta(days=1)
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return {
        "profile": {k: user[k] for k in user if k != "token_payload"},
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

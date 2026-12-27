from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator
from uuid import uuid4

from app.config import get_settings

_lock = threading.Lock()
_sqlite: sqlite3.Connection | None = None


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_datetime(value: datetime | str | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def is_expired(value: datetime | str | None) -> bool:
    dt = parse_datetime(value)
    if dt is None:
        return True
    return dt < datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid4())


def _sqlite_conn() -> sqlite3.Connection:
    global _sqlite
    settings = get_settings()
    settings.local_db_path.parent.mkdir(parents=True, exist_ok=True)
    if _sqlite is None:
        conn = sqlite3.connect(settings.local_db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        _sqlite = conn
    return _sqlite


def _adapt_sql(sql: str) -> str:
    settings = get_settings()
    if settings.is_local or not settings.database_url:
        return sql
    return sql.replace("?", "%s")


class Cursor:
    def __init__(self, raw: Any, postgres: bool):
        self.raw = raw
        self.postgres = postgres

    def fetchone(self) -> dict | None:
        row = self.raw.fetchone()
        if row is None:
            return None
        if self.postgres:
            return dict(row)
        return dict(row)

    def fetchall(self) -> list[dict]:
        rows = self.raw.fetchall()
        if self.postgres:
            return [dict(r) for r in rows]
        return [dict(r) for r in rows]

    @property
    def rowcount(self) -> int:
        return int(self.raw.rowcount or 0)


class Connection:
    def __init__(self, raw: Any, postgres: bool):
        self.raw = raw
        self.postgres = postgres

    def execute(self, sql: str, params: tuple | list = ()) -> Cursor:
        cur = self.raw.execute(_adapt_sql(sql), params)
        return Cursor(cur, self.postgres)

    def executescript(self, sql: str) -> None:
        if self.postgres:
            for statement in [s.strip() for s in sql.split(";") if s.strip()]:
                self.raw.execute(statement)
        else:
            self.raw.executescript(sql)

    def commit(self) -> None:
        self.raw.commit()

    def rollback(self) -> None:
        self.raw.rollback()


@contextmanager
def get_db() -> Iterator[Connection]:
    settings = get_settings()
    if settings.database_url and not settings.is_local:
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(settings.database_url, row_factory=dict_row) as raw:
            conn = Connection(raw, True)
            try:
                yield conn
                raw.commit()
            except Exception:
                raw.rollback()
                raise
        return

    with _lock:
        raw = _sqlite_conn()
        conn = Connection(raw, False)
        try:
            yield conn
            raw.commit()
        except Exception:
            raw.rollback()
            raise


SQLITE_SCHEMA = """
create table if not exists profiles (
  id text primary key,
  display_name text not null,
  avatar_kind text not null default 'preset',
  avatar_preset text not null default 'lotus',
  avatar_path text,
  language text not null default 'en',
  daily_target integer not null default 3,
  timezone text not null default 'Asia/Kolkata',
  adult_confirmed_at text,
  login_code_hash text,
  email text,
  password_hash text,
  last_seen_at text,
  created_at text not null
);
create table if not exists families (
  id text primary key,
  name text not null,
  slug text not null unique,
  created_by text not null,
  join_code_hash text,
  join_code_sealed text,
  created_at text not null
);
create table if not exists memberships (
  family_id text not null,
  user_id text not null,
  role text not null,
  status text not null,
  created_at text not null,
  primary key (family_id, user_id)
);
create table if not exists chapters (
  chapter integer primary key,
  name_sanskrit text not null,
  name_english text not null,
  name_hindi text,
  verse_count integer not null,
  summary text
);
create table if not exists verses (
  id integer primary key autoincrement,
  chapter integer not null,
  verse integer not null,
  speaker text,
  sanskrit text not null,
  iast text,
  meaning_en text not null,
  meaning_hi text,
  unique (chapter, verse)
);
create table if not exists verse_content (
  verse_id integer not null,
  lang text not null,
  example text,
  audio_path text,
  reviewed integer not null default 0,
  primary key (verse_id, lang)
);
create table if not exists questions (
  id text primary key,
  family_id text not null,
  verse_id integer not null,
  asked_by text,
  body text not null,
  audio_path text,
  created_at text not null,
  unique (id, family_id)
);
create table if not exists invites (
  id text primary key,
  family_id text not null,
  question_id text,
  kind text not null,
  token_hash text not null unique,
  created_by text,
  uses integer not null default 0,
  max_uses integer not null default 1,
  expires_at text not null,
  revoked_at text,
  created_at text not null
);
create table if not exists answers (
  id text primary key,
  question_id text not null,
  family_id text not null,
  speaker_name text not null,
  speaker_id text,
  original_path text not null,
  playback_path text,
  content_type text,
  sha256 text,
  duration_s integer,
  transcript text,
  translation text,
  translation_en text,
  translation_hi text,
  lang text,
  sarvam_job_id text,
  status text not null default 'uploading',
  consent_at text not null,
  approved_by text,
  approved_at text,
  created_at text not null,
  deleted_at text
);
create table if not exists reads (
  user_id text not null,
  verse_id integer not null,
  read_on text not null,
  primary key (user_id, verse_id, read_on)
);
create table if not exists jobs (
  id text primary key,
  kind text not null,
  ref_id text not null,
  status text not null default 'queued',
  attempts integer not null default 0,
  locked_at text,
  error text,
  run_after text,
  created_at text not null,
  unique (kind, ref_id)
);
create table if not exists exports (
  id text primary key,
  family_id text not null,
  requested_by text not null,
  status text not null default 'queued',
  zip_path text,
  expires_at text,
  created_at text not null
);
create table if not exists audit_log (
  id integer primary key autoincrement,
  family_id text,
  actor_id text,
  action text not null,
  at text not null
);
create index if not exists memberships_user_id_idx on memberships (user_id);
create index if not exists answers_family_created_idx on answers (family_id, created_at);
create index if not exists reads_user_read_on_idx on reads (user_id, read_on);
create index if not exists jobs_status_idx on jobs (status);
"""


def _sqlite_columns(db: Connection, table: str) -> set[str]:
    rows = db.execute(f"pragma table_info({table})").fetchall()
    return {row["name"] for row in rows}


def _ensure_sqlite_columns(db: Connection) -> None:
    answer_cols = _sqlite_columns(db, "answers")
    if "sarvam_job_id" not in answer_cols:
        db.execute("alter table answers add column sarvam_job_id text")
    if "translation_en" not in answer_cols:
        db.execute("alter table answers add column translation_en text")
    if "translation_hi" not in answer_cols:
        db.execute("alter table answers add column translation_hi text")
    job_cols = _sqlite_columns(db, "jobs")
    if "run_after" not in job_cols:
        db.execute("alter table jobs add column run_after text")
    profile_cols = _sqlite_columns(db, "profiles")
    if "login_code_hash" not in profile_cols:
        db.execute("alter table profiles add column login_code_hash text")
    if "email" not in profile_cols:
        db.execute("alter table profiles add column email text")
    if "password_hash" not in profile_cols:
        db.execute("alter table profiles add column password_hash text")
    if "last_seen_at" not in profile_cols:
        db.execute("alter table profiles add column last_seen_at text")
    db.execute(
        "create unique index if not exists profiles_email_idx on profiles (email) where email is not null"
    )
    family_cols = _sqlite_columns(db, "families")
    if "join_code_hash" not in family_cols:
        db.execute("alter table families add column join_code_hash text")
    if "join_code_sealed" not in family_cols:
        db.execute("alter table families add column join_code_sealed text")
    db.execute(
        "create unique index if not exists families_join_code_hash_idx on families (join_code_hash)"
    )


def backfill_join_codes() -> None:
    from app.security import hash_secret, new_code, seal

    with get_db() as db:
        rows = db.execute(
            "select id from families where join_code_hash is null or join_code_sealed is null"
        ).fetchall()
        for row in rows:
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
                    (digest, seal(code), row["id"]),
                )
                break


def init_db() -> None:
    settings = get_settings()
    if settings.is_local or not settings.database_url:
        with get_db() as db:
            db.executescript(SQLITE_SCHEMA)
            _ensure_sqlite_columns(db)
        backfill_join_codes()
        return
    missing = [
        name
        for name, value in (
            ("DATABASE_URL", settings.database_url),
            ("SUPABASE_URL", settings.supabase_url),
            ("SUPABASE_ANON_KEY", settings.supabase_anon_key),
            ("SUPABASE_SERVICE_ROLE_KEY", settings.supabase_service_role_key),
        )
        if not value
    ]
    if missing:
        raise RuntimeError("Production is missing " + ", ".join(missing))
    try:
        backfill_join_codes()
    except Exception:
        # Schema is applied in Supabase. Missing columns fail later on family routes.
        pass

from datetime import datetime, timedelta, timezone

from app.config import get_settings
from app.db import get_db, new_id, utcnow

MAX_ATTEMPTS = 6
STALE_RUNNING_MINUTES = 20
KIND_ORDER = {
    "process_answer": 0,
    "generate_question_audio": 1,
    "generate_verse_audio": 2,
    "build_export": 3,
}


def enqueue(kind: str, ref_id: str) -> None:
    with get_db() as db:
        existing = db.execute(
            "select id, status from jobs where kind = ? and ref_id = ?",
            (kind, str(ref_id)),
        ).fetchone()
        if existing:
            if existing["status"] == "failed":
                db.execute(
                    """
                    update jobs
                    set status = 'queued', attempts = 0, error = null,
                        locked_at = null, run_after = null
                    where id = ?
                    """,
                    (existing["id"],),
                )
            return
        db.execute(
            """
            insert into jobs (id, kind, ref_id, status, attempts, created_at)
            values (?, ?, ?, 'queued', 0, ?)
            """,
            (new_id(), kind, str(ref_id), utcnow()),
        )


def requeue_stale() -> None:
    cutoff = (
        datetime.now(timezone.utc) - timedelta(minutes=STALE_RUNNING_MINUTES)
    ).replace(microsecond=0).isoformat()
    with get_db() as db:
        db.execute(
            """
            update jobs
            set status = 'queued', locked_at = null
            where status = 'running' and locked_at is not null and locked_at < ?
            """,
            (cutoff,),
        )


def claim_job() -> dict | None:
    requeue_stale()
    now = utcnow()
    settings = get_settings()
    with get_db() as db:
        if settings.database_url and not settings.is_local:
            row = db.execute(
                """
                update jobs
                set status = 'running', attempts = attempts + 1, locked_at = ?
                where id = (
                  select id from jobs
                  where status = 'queued'
                    and (run_after is null or run_after <= ?)
                  order by
                    case kind
                      when 'process_answer' then 0
                      when 'generate_question_audio' then 1
                      when 'generate_verse_audio' then 2
                      else 3
                    end,
                    created_at
                  for update skip locked
                  limit 1
                )
                returning *
                """,
                (now, now),
            ).fetchone()
            return row

        rows = db.execute(
            """
            select * from jobs
            where status = 'queued'
              and (run_after is null or run_after <= ?)
            order by created_at
            """,
            (now,),
        ).fetchall()
        if not rows:
            return None
        rows.sort(key=lambda job: (KIND_ORDER.get(job["kind"], 9), job["created_at"] or ""))
        row = rows[0]
        db.execute(
            """
            update jobs
            set status = 'running', attempts = attempts + 1, locked_at = ?
            where id = ? and status = 'queued'
            """,
            (now, row["id"]),
        )
        claimed = db.execute("select * from jobs where id = ?", (row["id"],)).fetchone()
        if claimed and claimed["status"] == "running":
            return claimed
        return None


def finish_job(job_id: str, ok: bool, error: str | None = None) -> None:
    with get_db() as db:
        db.execute(
            "update jobs set status = ?, error = ?, run_after = null where id = ?",
            ("done" if ok else "failed", error, job_id),
        )


def retry_job(job_id: str, attempts: int, error: str, retryable: bool) -> None:
    if not retryable or attempts >= MAX_ATTEMPTS:
        finish_job(job_id, False, error)
        return
    delay = min(2 ** max(attempts, 1), 60)
    run_after = (
        datetime.now(timezone.utc) + timedelta(seconds=delay)
    ).replace(microsecond=0).isoformat()
    with get_db() as db:
        db.execute(
            """
            update jobs
            set status = 'queued', error = ?, locked_at = null, run_after = ?
            where id = ?
            """,
            (error, run_after, job_id),
        )

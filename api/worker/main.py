import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import get_db, init_db
from app.services.jobs import MAX_ATTEMPTS, claim_job, finish_job, retry_job
from app.services.sarvam import SarvamError
from worker.jobs import build_export, generate_question_audio, generate_verse_audio, process_answer

HANDLERS = {
    "process_answer": process_answer,
    "generate_question_audio": generate_question_audio,
    "build_export": build_export,
    "generate_verse_audio": generate_verse_audio,
}


def _safe_error(exc: Exception) -> str:
    text = str(exc).replace("\n", " ")
    return text[:240]


def loop() -> None:
    init_db()
    while True:
        job = claim_job()
        if not job:
            time.sleep(1.5)
            continue
        handler = HANDLERS.get(job["kind"])
        try:
            if not handler:
                raise RuntimeError(f"Unknown job {job['kind']}")
            handler(job["ref_id"])
            finish_job(job["id"], True)
        except SarvamError as exc:
            attempts = job.get("attempts") or 1
            retry_job(job["id"], attempts, _safe_error(exc), exc.retryable)
            if job["kind"] == "process_answer" and (not exc.retryable or attempts >= MAX_ATTEMPTS):
                _keep_answer_playable(job["ref_id"])
        except Exception as exc:
            attempts = job.get("attempts") or 1
            retry_job(job["id"], attempts, _safe_error(exc), True)
            if job["kind"] == "process_answer" and attempts >= MAX_ATTEMPTS:
                _keep_answer_playable(job["ref_id"])


def _keep_answer_playable(answer_id: str) -> None:
    with get_db() as db:
        answer = db.execute("select * from answers where id = ?", (answer_id,)).fetchone()
        if not answer or answer["status"] != "processing":
            return
        next_status = "ready" if answer.get("speaker_id") else "pending_review"
        db.execute("update answers set status = ? where id = ?", (next_status, answer_id))


if __name__ == "__main__":
    loop()

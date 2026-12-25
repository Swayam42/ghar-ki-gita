from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import get_db
from app.main import app
from app.services.jobs import enqueue, finish_job
from app.services.verse_audio import recite_key, recite_ref, remember
from app.storage import local_path, put_bytes
from worker.jobs import generate_verse_audio


def _login(client: TestClient, name: str) -> dict:
    token = client.post("/auth/demo", json={"display_name": name}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_browsing_verses_does_not_queue_bulbul_jobs():
    with TestClient(app) as client:
        headers = _login(client, "Listener")
        today = client.get("/verses/today", headers=headers)
        assert today.status_code == 200
        verse_id = today.json()["id"]
        for offset in range(5):
            opened = client.get(f"/verses/{verse_id + offset}", headers=headers)
            assert opened.status_code == 200
        with get_db() as db:
            before = db.execute(
                "select count(*) as n from jobs where kind = 'generate_verse_audio'"
            ).fetchone()["n"]
        listen = client.post(f"/verses/{verse_id}/listen", headers=headers)
        assert listen.status_code == 200
        with get_db() as db:
            queued = db.execute(
                "select count(*) as n from jobs where kind = 'generate_verse_audio'"
            ).fetchone()["n"]
        # Without SARVAM_API_KEY the worker must not be asked to speak 700 verses.
        assert queued == before


def test_done_jobs_are_not_requeued():
    with TestClient(app) as client:
        headers = _login(client, "Keeper")
        family = client.post("/families", headers=headers, json={"name": "Budget Ghar"}).json()
        question = client.post(
            f"/families/{family['id']}/questions",
            headers=headers,
            json={"verse_id": 1, "body": "How have you lived this?"},
        )
        assert question.status_code == 200
        enqueue("generate_question_audio", question.json()["id"])
        with get_db() as db:
            job = db.execute(
                "select id from jobs where kind = ? and ref_id = ?",
                ("generate_question_audio", question.json()["id"]),
            ).fetchone()
        if job:
            finish_job(job["id"], True)
            enqueue("generate_question_audio", question.json()["id"])
            with get_db() as db:
                again = db.execute("select status from jobs where id = ?", (job["id"],)).fetchone()
            assert again["status"] == "done"


def _audio_paths(verse_id: int) -> list[tuple[str, str | None]]:
    with get_db() as db:
        rows = db.execute(
            "select lang, audio_path from verse_content where verse_id = ?",
            (verse_id,),
        ).fetchall()
    return [(row["lang"], row["audio_path"]) for row in rows]


def _restore_audio_paths(verse_id: int, rows: list[tuple[str, str | None]]) -> None:
    with get_db() as db:
        for lang, path in rows:
            db.execute(
                "update verse_content set audio_path = ? where verse_id = ? and lang = ?",
                (path, verse_id, lang),
            )


def test_cached_verse_clip_is_reused_and_not_spoken_again():
    verse_id = 700
    original = _audio_paths(verse_id)
    try:
        with TestClient(app) as client:
            headers = _login(client, "CacheListener")
            verse = client.get(f"/verses/{verse_id}", headers=headers).json()
            key = recite_key(verse["chapter"], verse["verse"])
            put_bytes("verse-audio", key, b"ID3cached-verse")
            remember(verse_id, key)
            with get_db() as db:
                before = db.execute(
                    "select count(*) as n from jobs where kind = 'generate_verse_audio'"
                ).fetchone()["n"]
            first = client.post(f"/verses/{verse_id}/listen", headers=headers)
            second = client.post(f"/verses/{verse_id}/listen", headers=headers)
            assert first.status_code == 200
            assert second.status_code == 200
            assert first.json()["audio_url"]
            assert second.json()["audio_url"]
            assert first.json()["audio_pending"] is False
            assert second.json()["audio_pending"] is False
            with get_db() as db:
                after = db.execute(
                    "select count(*) as n from jobs where kind = 'generate_verse_audio'"
                ).fetchone()["n"]
            assert after == before
    finally:
        _restore_audio_paths(verse_id, original)
        leftover = local_path("verse-audio", key)
        if leftover.exists():
            leftover.unlink()


def test_two_listens_share_one_verse_job(monkeypatch):
    verse_id = 699
    original = _audio_paths(verse_id)
    calls = {"n": 0}

    def fake_synth(_sanskrit: str) -> bytes:
        calls["n"] += 1
        return b"ID3once-only"

    monkeypatch.setenv("SARVAM_API_KEY", "test-key-not-real")
    monkeypatch.setattr("worker.jobs.synthesize_verse", fake_synth)
    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            headers = _login(client, "OnceListener")
            with get_db() as db:
                db.execute(
                    "update verse_content set audio_path = null where verse_id = ?",
                    (verse_id,),
                )
            first = client.post(f"/verses/{verse_id}/listen", headers=headers)
            second = client.post(f"/verses/{verse_id}/listen", headers=headers)
            assert first.status_code == 200
            assert second.status_code == 200
            generate_verse_audio(recite_ref(verse_id))
            generate_verse_audio(recite_ref(verse_id))
            third = client.post(f"/verses/{verse_id}/listen", headers=headers)
            assert third.json()["audio_url"]
            assert third.json()["audio_pending"] is False
            with get_db() as db:
                jobs = db.execute(
                    """
                    select count(*) as n from jobs
                    where kind = 'generate_verse_audio' and ref_id = ?
                    """,
                    (f"{verse_id}:recite",),
                ).fetchone()["n"]
            assert jobs == 1
            assert calls["n"] == 1
    finally:
        _restore_audio_paths(verse_id, original)
        with get_db() as db:
            verse = db.execute(
                "select chapter, verse from verses where id = ?",
                (verse_id,),
            ).fetchone()
            db.execute(
                "delete from jobs where kind = ? and ref_id = ?",
                ("generate_verse_audio", f"{verse_id}:recite"),
            )
        if verse:
            leftover = local_path(
                "verse-audio",
                recite_key(verse["chapter"], verse["verse"]),
            )
            if leftover.exists():
                leftover.unlink()
        monkeypatch.setenv("SARVAM_API_KEY", "")
        get_settings.cache_clear()

from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.services.jobs import enqueue, finish_job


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
        listen = client.post(f"/verses/{verse_id}/listen", headers=headers)
        assert listen.status_code == 200
        with get_db() as db:
            queued = db.execute(
                "select count(*) as n from jobs where kind = 'generate_verse_audio'"
            ).fetchone()["n"]
        # Without SARVAM_API_KEY the worker must not be asked to speak 700 verses.
        assert queued == 0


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

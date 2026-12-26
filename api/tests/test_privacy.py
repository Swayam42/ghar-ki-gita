from fastapi.testclient import TestClient

from app.main import app


def _login(client: TestClient, name: str) -> dict:
    token = client.post("/auth/demo", json={"display_name": name}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_pending_and_outsider_cannot_read_family():
    with TestClient(app) as client:
        keeper = _login(client, "Keeper")
        family = client.post("/families", headers=keeper, json={"name": "Privacy Ghar"}).json()
        family_id = family["id"]

        invite = client.post(
            f"/families/{family_id}/invites",
            headers=keeper,
            json={"kind": "member"},
        ).json()

        guest = _login(client, "Guest")
        joined = client.post("/join", headers=guest, json={"token": invite["token"]})
        assert joined.status_code == 200
        assert joined.json()["status"] == "active"
        opened = client.get(f"/families/{family_id}/memories", headers=guest)
        assert opened.status_code == 200

        pending = _login(client, "Pending")
        asked = client.post("/join", headers=pending, json={"code": family["join_code"]})
        assert asked.status_code == 200
        assert asked.json()["status"] == "pending"
        denied_pending = client.get(f"/families/{family_id}/memories", headers=pending)
        assert denied_pending.status_code == 404

        outsider = _login(client, "Outsider")
        denied_outsider = client.get(f"/families/{family_id}", headers=outsider)
        assert denied_outsider.status_code == 404

        verse = client.get("/verses/today", headers=keeper).json()
        question = client.post(
            f"/families/{family_id}/questions",
            headers=keeper,
            json={"verse_id": verse["id"], "body": "How have you lived this?"},
        ).json()
        elder_invite = client.post(
            f"/families/{family_id}/invites",
            headers=keeper,
            json={"kind": "elder", "question_id": question["id"]},
        ).json()
        session = client.post("/elder/session", json={"token": elder_invite["token"]})
        assert session.status_code == 200
        elder_headers = {"Authorization": f"Bearer {session.json()['token']}"}
        blocked = client.get(f"/families/{family_id}/memories", headers=elder_headers)
        assert blocked.status_code == 401


def test_translate_answer_hides_from_outsiders():
    with TestClient(app) as client:
        keeper = _login(client, "Translate Keeper")
        family = client.post("/families", headers=keeper, json={"name": "Translate Ghar"}).json()
        outsider = _login(client, "Translate Outsider")
        denied = client.post(
            f"/families/{family['id']}/answers/missing/translate",
            headers=outsider,
        )
        assert denied.status_code == 404


def test_verse_list_does_not_require_sarvam():
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert isinstance(health.json()["sarvam"], bool)
        chapters = client.get("/chapters")
        assert chapters.status_code == 200
        assert len(chapters.json()) == 18

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_demo_flow():
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["verses"] == 700

        login = client.post("/auth/demo", json={"display_name": "Asha"})
        assert login.status_code == 200
        token = login.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        me = client.get("/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["profile"]["display_name"] == "Asha"

        today = client.get("/verses/today", headers=headers)
        assert today.status_code == 200
        verse_id = today.json()["id"]

        family = client.post("/families", headers=headers, json={"name": "Test Ghar"})
        assert family.status_code == 200
        family_id = family.json()["id"]

        outsider = client.post("/auth/demo", json={"display_name": "Outsider"}).json()["token"]
        denied = client.get(
            f"/families/{family_id}/memories",
            headers={"Authorization": f"Bearer {outsider}"},
        )
        assert denied.status_code == 404

        question = client.post(
            f"/families/{family_id}/questions",
            headers=headers,
            json={"verse_id": verse_id, "body": "How have you lived this?"},
        )
        assert question.status_code == 200


def test_verse_has_previous_and_next_ids():
    with TestClient(app) as client:
        first = client.get("/verses/1").json()
        last = client.get("/verses/700").json()
        chapter_end = client.get("/verses/47").json()
        assert first["prev_id"] is None
        assert first["next_id"] == 2
        assert first["chapter_count"] == 47
        assert chapter_end["chapter"] == 1
        assert chapter_end["verse"] == 47
        assert chapter_end["next_id"] == 48
        assert last["next_id"] is None
        assert last["prev_id"] == 699

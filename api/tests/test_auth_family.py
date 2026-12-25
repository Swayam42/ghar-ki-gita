from fastapi.testclient import TestClient

from app.main import app


def test_login_does_not_create_an_account():
    with TestClient(app) as client:
        missing = client.post("/auth/login", json={"display_name": "Nobody Here", "login_code": "ABCD-EFGH"})
        assert missing.status_code == 401

        created = client.post(
            "/auth/signup",
            json={"display_name": "Meera", "language": "hi", "adult_confirmed": True},
        )
        assert created.status_code == 200
        code = created.json()["login_code"]
        assert code
        first_id = created.json()["profile"]["id"]

        again = client.post("/auth/signup", json={"display_name": "Meera", "adult_confirmed": True})
        assert again.status_code == 200
        assert again.json()["profile"]["id"] != first_id

        bad = client.post("/auth/login", json={"display_name": "Meera", "login_code": "ZZZZ-ZZZZ"})
        assert bad.status_code == 401

        restored = client.post("/auth/login", json={"display_name": "Meera", "login_code": code})
        assert restored.status_code == 200
        assert restored.json()["profile"]["id"] == first_id
        me = client.get("/me", headers={"Authorization": f"Bearer {restored.json()['token']}"})
        assert me.status_code == 200
        assert "login_code_hash" not in me.json()["profile"]
        assert me.json()["profile"]["language"] == "hi"


def test_family_code_join_stays_private_until_approval():
    with TestClient(app) as client:
        keeper = client.post(
            "/auth/signup",
            json={"display_name": "Keeper Code", "adult_confirmed": True},
        ).json()
        keeper_headers = {"Authorization": f"Bearer {keeper['token']}"}
        family = client.post("/families", headers=keeper_headers, json={"name": "Code Ghar"}).json()
        assert family["join_code"]
        family_id = family["id"]

        listed = client.get("/families", headers=keeper_headers).json()
        assert "join_code" not in listed[0]
        assert "join_code_hash" not in listed[0]
        assert "join_code_sealed" not in listed[0]

        detail = client.get(f"/families/{family_id}", headers=keeper_headers).json()
        assert detail["join_code"] == family["join_code"]

        guest = client.post(
            "/auth/signup",
            json={"display_name": "Guest Code", "adult_confirmed": True},
        ).json()
        guest_headers = {"Authorization": f"Bearer {guest['token']}"}

        wrong = client.post("/join", headers=guest_headers, json={"code": "ZZZZ-ZZZZ"})
        assert wrong.status_code == 404

        joined = client.post("/join", headers=guest_headers, json={"code": family["join_code"]})
        assert joined.status_code == 200
        assert joined.json()["status"] == "pending"

        pending_view = client.get(f"/families/{family_id}", headers=guest_headers)
        assert pending_view.status_code == 404
        memories = client.get(f"/families/{family_id}/memories", headers=guest_headers)
        assert memories.status_code == 404

        guest_list = client.get("/families", headers=guest_headers).json()
        assert guest_list[0]["status"] == "pending"
        assert "join_code" not in guest_list[0]

        approve = client.post(
            f"/families/{family_id}/members/{guest['profile']['id']}",
            headers=keeper_headers,
        )
        assert approve.status_code == 200
        opened = client.get(f"/families/{family_id}", headers=guest_headers)
        assert opened.status_code == 200
        assert "join_code" not in opened.json()

        rotated = client.post(f"/families/{family_id}/join-code", headers=keeper_headers)
        assert rotated.status_code == 200
        assert rotated.json()["join_code"] != family["join_code"]

        late = client.post(
            "/auth/signup",
            json={"display_name": "Late Guest", "adult_confirmed": True},
        ).json()
        stale = client.post(
            "/join",
            headers={"Authorization": f"Bearer {late['token']}"},
            json={"code": family["join_code"]},
        )
        assert stale.status_code == 404

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def _email(prefix: str) -> str:
    return f"{prefix}.{uuid4().hex[:10]}@example.com"


def _signup(client: TestClient, name: str, email: str, password: str = "family-house", language: str = "en"):
    return client.post(
        "/auth/signup",
        json={
            "display_name": name,
            "email": email,
            "password": password,
            "language": language,
            "adult_confirmed": True,
        },
    )


def test_login_does_not_create_an_account():
    with TestClient(app) as client:
        missing = client.post("/auth/login", json={"email": "nobody@example.com", "password": "family-house"})
        assert missing.status_code == 401

        email = _email("meera")
        created = _signup(client, "Meera", email, language="hi")
        assert created.status_code == 200
        assert "login_code" not in created.json()
        assert "password_hash" not in created.json()["profile"]
        first_id = created.json()["profile"]["id"]
        assert created.json()["profile"]["email"] == email

        again = _signup(client, "Meera", email)
        assert again.status_code == 409

        other = _signup(client, "Meera", _email("meera.two"))
        assert other.status_code == 200
        assert other.json()["profile"]["id"] != first_id

        bad = client.post("/auth/login", json={"email": email, "password": "wrong-password"})
        assert bad.status_code == 401
        unknown = client.post("/auth/login", json={"email": "missing.person@example.com", "password": "wrong-password"})
        assert unknown.status_code == 401
        assert unknown.json()["detail"] == bad.json()["detail"]

        underage = client.post(
            "/auth/signup",
            json={
                "display_name": "Young",
                "email": _email("young"),
                "password": "family-house",
                "adult_confirmed": False,
            },
        )
        assert underage.status_code == 400

        restored = client.post("/auth/login", json={"email": email.upper(), "password": "family-house"})
        assert restored.status_code == 200
        assert restored.json()["profile"]["id"] == first_id
        me = client.get("/me", headers={"Authorization": f"Bearer {restored.json()['token']}"})
        assert me.status_code == 200
        assert "login_code_hash" not in me.json()["profile"]
        assert "password_hash" not in me.json()["profile"]
        assert me.json()["profile"]["language"] == "hi"


def test_older_return_code_can_move_to_email_login():
    from app.auth import create_local_token
    from app.db import get_db, new_id, utcnow
    from app.security import hash_secret

    with TestClient(app) as client:
        user_id = new_id()
        name = f"Older Asha {user_id[:8]}"
        with get_db() as db:
            db.execute(
                """
                insert into profiles (
                  id, display_name, avatar_kind, avatar_preset, language,
                  daily_target, timezone, adult_confirmed_at, login_code_hash, created_at
                ) values (?, ?, 'preset', 'lotus', 'en', 3, 'Asia/Kolkata', ?, ?, ?)
                """,
                (user_id, name, utcnow(), hash_secret("WXYZ-2345"), utcnow()),
            )
        email = _email("older.asha")
        upgraded = client.post(
            "/auth/upgrade",
            json={
                "display_name": name,
                "login_code": "WXYZ-2345",
                "email": email,
                "password": "family-house",
            },
        )
        assert upgraded.status_code == 200
        assert upgraded.json()["profile"]["id"] == user_id
        restored = client.post(
            "/auth/login",
            json={"email": email, "password": "family-house"},
        )
        assert restored.status_code == 200
        assert restored.json()["profile"]["id"] == user_id
        token = create_local_token(user_id)
        me = client.get("/me", headers={"Authorization": f"Bearer {token}"})
        assert me.json()["profile"]["email"] == email


def test_family_code_join_stays_private_until_approval():
    with TestClient(app) as client:
        keeper = _signup(client, "Keeper Code", _email("keeper.code")).json()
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

        guest = _signup(client, "Guest Code", _email("guest.code")).json()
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

        late = _signup(client, "Late Guest", _email("late.guest")).json()
        stale = client.post(
            "/join",
            headers={"Authorization": f"Bearer {late['token']}"},
            json={"code": family["join_code"]},
        )
        assert stale.status_code == 404


def test_family_members_can_see_who_is_here():
    with TestClient(app) as client:
        keeper = _signup(client, "Here Keeper", _email("here.keeper")).json()
        keeper_headers = {"Authorization": f"Bearer {keeper['token']}"}
        family = client.post("/families", headers=keeper_headers, json={"name": "Here Ghar"}).json()
        guest = _signup(client, "Here Guest", _email("here.guest")).json()
        guest_headers = {"Authorization": f"Bearer {guest['token']}"}
        invite = client.post(
            f"/families/{family['id']}/invites",
            headers=keeper_headers,
            json={"kind": "member"},
        ).json()
        joined = client.post("/join", headers=guest_headers, json={"token": invite["token"]})
        assert joined.status_code == 200
        assert joined.json()["status"] == "active"
        client.get("/me", headers=guest_headers)
        detail = client.get(f"/families/{family['id']}", headers=keeper_headers).json()
        names = {member["display_name"]: member for member in detail["members"]}
        assert names["Here Keeper"]["here"] is True
        assert names["Here Guest"]["here"] is True
        assert "email" not in names["Here Guest"]
        assert "last_seen_at" not in names["Here Guest"]


def test_invite_link_joins_immediately_and_fails_closed():
    with TestClient(app) as client:
        keeper = _signup(client, "Invite Keeper", _email("invite.keeper")).json()
        keeper_headers = {"Authorization": f"Bearer {keeper['token']}"}
        family = client.post("/families", headers=keeper_headers, json={"name": "Invite Ghar"}).json()
        invite = client.post(
            f"/families/{family['id']}/invites",
            headers=keeper_headers,
            json={"kind": "member"},
        ).json()

        guest = _signup(client, "Invite Guest", _email("invite.guest")).json()
        guest_headers = {"Authorization": f"Bearer {guest['token']}"}

        missing = client.post("/join", headers=guest_headers, json={"token": "short"})
        assert missing.status_code == 404

        wrong_slug = client.post(
            "/join",
            headers=guest_headers,
            json={"token": invite["token"], "slug": "not-this-family"},
        )
        assert wrong_slug.status_code == 404

        joined = client.post(
            "/join",
            headers=guest_headers,
            json={"token": invite["token"], "slug": family["slug"]},
        )
        assert joined.status_code == 200
        assert joined.json()["status"] == "active"
        opened = client.get(f"/families/{family['id']}", headers=guest_headers)
        assert opened.status_code == 200
        assert "join_code" not in opened.json()
        memories = client.get(f"/families/{family['id']}/memories", headers=guest_headers)
        assert memories.status_code == 200

        again = client.post("/join", headers=guest_headers, json={"token": invite["token"]})
        assert again.status_code == 200
        assert again.json()["status"] == "active"

        revoked = client.post(
            f"/families/{family['id']}/invites",
            headers=keeper_headers,
            json={"kind": "member"},
        ).json()
        client.delete(
            f"/families/{family['id']}/invites/{revoked['id']}",
            headers=keeper_headers,
        )
        late = _signup(client, "Late Invite", _email("late.invite")).json()
        blocked = client.post(
            "/join",
            headers={"Authorization": f"Bearer {late['token']}"},
            json={"token": revoked["token"]},
        )
        assert blocked.status_code == 404

        outsider = _signup(client, "Invite Outsider", _email("invite.outsider")).json()
        denied = client.get(
            f"/families/{family['id']}/memories",
            headers={"Authorization": f"Bearer {outsider['token']}"},
        )
        assert denied.status_code == 404

        removed = client.delete(
            f"/families/{family['id']}/members/{guest['profile']['id']}",
            headers=keeper_headers,
        )
        assert removed.status_code == 200
        fresh = client.post(
            f"/families/{family['id']}/invites",
            headers=keeper_headers,
            json={"kind": "member"},
        ).json()
        back = client.post("/join", headers=guest_headers, json={"token": fresh["token"]})
        assert back.status_code == 200
        assert back.json()["status"] == "pending"
        still_out = client.get(f"/families/{family['id']}", headers=guest_headers)
        assert still_out.status_code == 404

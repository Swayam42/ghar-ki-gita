from fastapi.testclient import TestClient

from app.main import app


def test_verse_includes_real_life_example():
    with TestClient(app) as client:
        token = client.post("/auth/demo", json={"display_name": "Reader"}).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        verse = client.get("/verses/1", headers=headers)
        assert verse.status_code == 200
        example = verse.json()["example"]
        assert "Lesson:" in example
        assert "Try this:" in example
        assert "Today:" in example
        assert "my sons" in example.lower() or "attachment" in example.lower()

        later = client.get("/verses/48", headers=headers)
        assert later.status_code == 200
        later_example = later.json()["example"]
        assert "Lesson:" in later_example
        assert "Try this:" in later_example
        assert "Today:" in later_example
        assert "tell one person at home what this verse is asking" not in later_example
        assert "tears" in later_example.lower() or "crying" in later_example.lower()

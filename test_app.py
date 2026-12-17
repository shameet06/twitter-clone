from fastapi.testclient import TestClient
from app import create_app


def test_post(tmp_path):
    app = create_app(tmp_path / "test.db")

    with TestClient(app) as client:
        client.post("/create_user", data={
            "username": "HarryKane",
            "password": "OurSeasonIsCooked",
            "confirm": "OurSeasonIsCooked"
        })

        client.post("/login", data={
            "username": "HarryKane",
            "password": "OurSeasonIsCooked"
        })

        client.post("/create_message", data={
            "message": "Hopefully Bayern Will Win Our Next Game!"
        })

        feed = client.get("/").text
        first = feed.split("<article")[1].split("</article>")[0]

        assert "Hopefully Bayern Will Win Our Next Game!" in first
        assert "HarryKane" in first


def test_rejected_requests(tmp_path):
    app = create_app(tmp_path / "test.db")

    with TestClient(app) as client:
        client.post("/create_user", data={
            "username": "Musiala",
            "password": "MiaSanMia",
            "confirm": "MiaSanMia"
        })

        client.post("/login", data={
            "username": "Musiala",
            "password": "Dortmund"
        })

        assert 'href="/logout"' not in client.get("/").text

        client.post("/create_message", data={
            "message": "Dortmund is better than Bayern"
        })

        assert "Dortmund is better than Bayern" not in client.get("/").text


def test_sql_injection(tmp_path):
    app = create_app(tmp_path / "test.db")

    with TestClient(app) as client:
        client.post("/create_user", data={
            "username": "Neuer",
            "password": "Mylastseason",
            "confirm": "Mylastseason"
        })

        client.post("/login", data={
            "username": "Neuer' --",
            "password": "Mylastseason"
        })

        assert 'href="/logout"' not in client.get("/").text

        client.post("/login", data={
            "username": "Neuer",
            "password": "Mylastseason"
        })

        assert 'href="/logout"' in client.get("/").text
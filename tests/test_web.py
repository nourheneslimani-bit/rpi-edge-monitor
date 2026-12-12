"""Tests de l'API REST Flask."""

import pytest

from src.storage import Storage
from src.web import create_app


@pytest.fixture
def client(tmp_path):
    storage = Storage(tmp_path / "web.db")
    app = create_app(storage)
    app.config["TESTING"] = True
    yield app.test_client(), storage
    storage.close()


def test_latest_vide(client):
    c, _ = client
    assert c.get("/api/latest").status_code == 404


def test_api(client):
    c, storage = client
    for i in range(5):
        storage.insert(22.0 + i, 45.0, 1013.0, 0, 0, 0, anomaly=(i == 4),
                       presence=False, reason="test" if i == 4 else "")
    assert c.get("/api/latest").get_json()["temperature"] == 26.0
    assert len(c.get("/api/history?limit=3").get_json()) == 3
    assert len(c.get("/api/alerts").get_json()) == 1
    assert c.get("/api/history?limit=abc").status_code == 200


def test_dashboard(client):
    c, _ = client
    res = c.get("/")
    assert res.status_code == 200
    assert "RPi Edge Monitor" in res.get_data(as_text=True)

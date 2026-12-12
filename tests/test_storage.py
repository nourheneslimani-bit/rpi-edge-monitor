"""Tests du stockage SQLite."""

import threading

import pytest

from src.storage import Storage


@pytest.fixture
def storage(tmp_path):
    s = Storage(tmp_path / "test.db")
    yield s
    s.close()


def add(storage, anomaly=False, temperature=22.0, presence=False, reason=""):
    return storage.insert(
        temperature=temperature, humidity=45.0, pressure=1013.0,
        z_temperature=0.5, z_humidity=-0.2, z_pressure=0.1,
        anomaly=anomaly, presence=presence, reason=reason,
    )


def test_base_vide(storage):
    assert storage.latest() is None
    assert storage.history() == []
    assert storage.alerts() == []
    assert storage.count() == 0


def test_insertion_et_lecture(storage):
    row_id = add(storage, temperature=23.5, presence=True)
    latest = storage.latest()
    assert latest["id"] == row_id
    assert latest["temperature"] == 23.5
    assert latest["presence"] is True
    assert latest["anomaly"] is False
    assert latest["z_temperature"] == 0.5
    assert "timestamp" in latest


def test_historique_ordre_chronologique_et_limite(storage):
    for i in range(10):
        add(storage, temperature=20.0 + i)
    history = storage.history(limit=5)
    assert len(history) == 5
    assert [m["temperature"] for m in history] == [25.0, 26.0, 27.0, 28.0, 29.0]


def test_alertes_filtrees(storage):
    add(storage)
    add(storage, anomaly=True, reason="température > 35 °C")
    add(storage)
    add(storage, anomaly=True, reason="humidité > 80 %")
    alerts = storage.alerts()
    assert len(alerts) == 2
    assert all(a["anomaly"] for a in alerts)
    assert alerts[0]["reason"] == "humidité > 80 %"  # la plus récente d'abord


def test_persistance_sur_disque(tmp_path):
    path = tmp_path / "persist.db"
    s = Storage(path)
    add(s, temperature=19.0)
    s.close()
    s2 = Storage(path)
    assert s2.latest()["temperature"] == 19.0
    s2.close()


def test_acces_concurrent(storage):
    def writer():
        for _ in range(50):
            add(storage)

    threads = [threading.Thread(target=writer) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert storage.count() == 200

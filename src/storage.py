"""Stockage des mesures dans une base SQLite locale.

Une seule table ``measurements`` : horodatage, mesures, scores z,
indicateur d'anomalie (avec sa cause) et présence.
L'accès est protégé par un verrou car le thread d'acquisition écrit
pendant que le serveur web lit.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS measurements (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp     TEXT    NOT NULL,   -- ISO 8601 (UTC)
    temperature   REAL    NOT NULL,   -- °C
    humidity      REAL    NOT NULL,   -- %
    pressure      REAL    NOT NULL,   -- hPa
    z_temperature REAL    NOT NULL,
    z_humidity    REAL    NOT NULL,
    z_pressure    REAL    NOT NULL,
    anomaly       INTEGER NOT NULL,   -- 0 / 1
    reason        TEXT    NOT NULL DEFAULT '',
    presence      INTEGER NOT NULL    -- 0 / 1
);
CREATE INDEX IF NOT EXISTS idx_measurements_anomaly ON measurements(anomaly);
"""

COLUMNS = (
    "id", "timestamp", "temperature", "humidity", "pressure",
    "z_temperature", "z_humidity", "z_pressure", "anomaly", "reason", "presence",
)


class Storage:
    """Accès thread-safe à la base SQLite."""

    def __init__(self, db_path: str | Path) -> None:
        db_path = str(db_path)
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def insert(
        self,
        temperature: float,
        humidity: float,
        pressure: float,
        z_temperature: float,
        z_humidity: float,
        z_pressure: float,
        anomaly: bool,
        presence: bool,
        reason: str = "",
        timestamp: datetime | None = None,
    ) -> int:
        """Ajoute une mesure et retourne son identifiant."""
        ts = (timestamp or datetime.now(timezone.utc)).isoformat(timespec="seconds")
        with self._lock:
            cur = self._conn.execute(
                """INSERT INTO measurements
                   (timestamp, temperature, humidity, pressure,
                    z_temperature, z_humidity, z_pressure, anomaly, reason, presence)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (ts, temperature, humidity, pressure, z_temperature, z_humidity,
                 z_pressure, int(anomaly), reason, int(presence)),
            )
            self._conn.commit()
            return cur.lastrowid

    def _query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["anomaly"] = bool(item["anomaly"])
            item["presence"] = bool(item["presence"])
            result.append(item)
        return result

    def latest(self) -> dict | None:
        """Dernière mesure enregistrée (ou None si la base est vide)."""
        rows = self._query("SELECT * FROM measurements ORDER BY id DESC LIMIT 1")
        return rows[0] if rows else None

    def history(self, limit: int = 300) -> list[dict]:
        """Les ``limit`` dernières mesures, de la plus ancienne à la plus récente."""
        rows = self._query(
            "SELECT * FROM measurements ORDER BY id DESC LIMIT ?", (int(limit),)
        )
        return list(reversed(rows))

    def alerts(self, limit: int = 50) -> list[dict]:
        """Les ``limit`` dernières anomalies, de la plus récente à la plus ancienne."""
        return self._query(
            "SELECT * FROM measurements WHERE anomaly = 1 ORDER BY id DESC LIMIT ?",
            (int(limit),),
        )

    def count(self) -> int:
        with self._lock:
            return self._conn.execute("SELECT COUNT(*) FROM measurements").fetchone()[0]

    def close(self) -> None:
        with self._lock:
            self._conn.close()

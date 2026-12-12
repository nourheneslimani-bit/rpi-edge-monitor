"""Tableau de bord Flask et API REST.

Routes :
    GET /                 -> tableau de bord (HTML + Chart.js)
    GET /api/latest       -> dernière mesure
    GET /api/history      -> historique (?limit=300, max 5000)
    GET /api/alerts       -> dernières anomalies (?limit=50, max 1000)
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from . import config
from .storage import Storage


def _limit(default: int, maximum: int) -> int:
    """Lit le paramètre ?limit= en le bornant à [1, maximum]."""
    try:
        value = int(request.args.get("limit", default))
    except (TypeError, ValueError):
        value = default
    return max(1, min(value, maximum))


def create_app(storage: Storage) -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            simulation=config.SIMULATION,
            period=config.SAMPLE_PERIOD_S,
            temp_max=config.TEMP_MAX_C,
            humidity_max=config.HUMIDITY_MAX_PCT,
        )

    @app.get("/api/latest")
    def api_latest():
        latest = storage.latest()
        if latest is None:
            return jsonify({"error": "aucune mesure pour le moment"}), 404
        return jsonify(latest)

    @app.get("/api/history")
    def api_history():
        return jsonify(storage.history(_limit(300, 5000)))

    @app.get("/api/alerts")
    def api_alerts():
        return jsonify(storage.alerts(_limit(50, 1000)))

    return app

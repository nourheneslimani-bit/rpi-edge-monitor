"""Point d'entrée : thread d'acquisition + serveur web.

Lancement (depuis la racine du dépôt) :
    python -m src.main                  # sur le Raspberry Pi
    SIMULATION=1 python -m src.main     # sur PC, sans matériel
"""

from __future__ import annotations

import logging
import signal
import threading
import time

from . import config
from .actuators import create_alerter
from .anomaly import AnomalyEngine
from .sensors import create_sensors
from .storage import Storage
from .web import create_app

log = logging.getLogger("rpi-edge-monitor")


def acquisition_loop(sensors, engine: AnomalyEngine, alerter, storage: Storage,
                     stop_event: threading.Event) -> None:
    """Boucle d'acquisition : lecture -> détection -> alerte -> stockage."""
    while not stop_event.is_set():
        start = time.monotonic()
        try:
            reading = sensors.read()
            result = engine.analyze(reading.temperature, reading.humidity, reading.pressure)
            alerter.set_alert(result.anomaly)
            storage.insert(
                temperature=reading.temperature,
                humidity=reading.humidity,
                pressure=reading.pressure,
                z_temperature=result.z_temperature,
                z_humidity=result.z_humidity,
                z_pressure=result.z_pressure,
                anomaly=result.anomaly,
                presence=reading.presence,
                reason=result.reason,
            )
            if result.anomaly:
                log.warning("ANOMALIE T=%.2f°C H=%.2f%% P=%.2fhPa -> %s",
                            reading.temperature, reading.humidity,
                            reading.pressure, result.reason)
            else:
                log.debug("T=%.2f H=%.2f P=%.2f présence=%s",
                          reading.temperature, reading.humidity,
                          reading.pressure, reading.presence)
        except Exception:  # un capteur défaillant ne doit pas arrêter le service
            log.exception("Erreur pendant l'acquisition")
        # Attente jusqu'à la prochaine période (interrompue proprement par stop_event).
        elapsed = time.monotonic() - start
        stop_event.wait(max(0.0, config.SAMPLE_PERIOD_S - elapsed))


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s : %(message)s",
    )
    log.info("Démarrage (mode %s), base : %s",
             "SIMULATION" if config.SIMULATION else "MATÉRIEL", config.DB_PATH)

    storage = Storage(config.DB_PATH)
    sensors = create_sensors()
    alerter = create_alerter()
    engine = AnomalyEngine()
    stop_event = threading.Event()

    # systemd envoie SIGTERM à l'arrêt : on le traite comme Ctrl+C.
    def _on_sigterm(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _on_sigterm)

    worker = threading.Thread(
        target=acquisition_loop,
        args=(sensors, engine, alerter, storage, stop_event),
        name="acquisition",
        daemon=True,
    )
    worker.start()

    app = create_app(storage)
    log.info("Tableau de bord : http://localhost:%d", config.WEB_PORT)
    try:
        # use_reloader=False : sinon Flask lancerait deux threads d'acquisition.
        app.run(host=config.WEB_HOST, port=config.WEB_PORT,
                debug=False, use_reloader=False)
    except KeyboardInterrupt:
        pass
    finally:
        log.info("Arrêt en cours...")
        stop_event.set()
        worker.join(timeout=config.SAMPLE_PERIOD_S + 1)
        alerter.close()
        sensors.close()
        storage.close()


if __name__ == "__main__":
    main()

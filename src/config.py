"""Configuration centrale du projet.

Toutes les valeurs peuvent être surchargées par des variables d'environnement,
ce qui évite de modifier le code entre le PC (simulation) et le Raspberry Pi.
"""

import os
from pathlib import Path


def _env_bool(name: str, default: bool = False) -> bool:
    """Lit une variable d'environnement booléenne (1/true/yes/on)."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


# --- Mode de fonctionnement -------------------------------------------------
# SIMULATION=1 : aucune bibliothèque matérielle n'est importée, les mesures
# sont générées de façon réaliste (utile pour tester sur PC Windows).
SIMULATION = _env_bool("SIMULATION", False)

# --- Acquisition ------------------------------------------------------------
SAMPLE_PERIOD_S = float(os.environ.get("SAMPLE_PERIOD_S", "2.0"))

# --- Capteur BME280 (I2C) ---------------------------------------------------
I2C_BUS = int(os.environ.get("I2C_BUS", "1"))
BME280_ADDRESS = int(os.environ.get("BME280_ADDRESS", "0x76"), 16)

# --- Broches GPIO (numérotation BCM) ----------------------------------------
PIR_PIN = 17      # Capteur de présence HC-SR501
LED_PIN = 27      # LED d'alerte (résistance 220 ohms en série)
BUZZER_PIN = 22   # Buzzer actif

# --- Détection d'anomalies --------------------------------------------------
ZSCORE_WINDOW = int(os.environ.get("ZSCORE_WINDOW", "60"))        # échantillons
ZSCORE_THRESHOLD = float(os.environ.get("ZSCORE_THRESHOLD", "3.0"))
ZSCORE_MIN_SAMPLES = int(os.environ.get("ZSCORE_MIN_SAMPLES", "30"))  # préchauffage

# Seuils fixes de sécurité (déclenchent une alerte quel que soit le score z)
TEMP_MAX_C = float(os.environ.get("TEMP_MAX_C", "35.0"))
HUMIDITY_MAX_PCT = float(os.environ.get("HUMIDITY_MAX_PCT", "80.0"))

# --- Alerte -----------------------------------------------------------------
BUZZER_BEEPS = 3          # nombre de bips par alerte
BUZZER_ON_S = 0.15
BUZZER_OFF_S = 0.10

# --- Stockage ---------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("DB_PATH", BASE_DIR / "data" / "monitor.db"))

# --- Serveur web ------------------------------------------------------------
WEB_HOST = os.environ.get("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.environ.get("WEB_PORT", "5000"))

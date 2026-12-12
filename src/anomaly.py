"""Détection d'anomalies exécutée localement sur la carte.

Principe : pour chaque grandeur (température, humidité, pression), on garde
une fenêtre glissante des N dernières valeurs *normales*. Une nouvelle valeur
est jugée anormale si son score z

    z = (x - moyenne) / écart-type

dépasse le seuil en valeur absolue. Les valeurs anormales ne sont pas
ajoutées à la fenêtre, pour ne pas « polluer » la référence.

Des seuils fixes de sécurité complètent le score z (ex. température > 35 °C).
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from . import config


class ZScoreDetector:
    """Détecteur par score z sur une fenêtre glissante."""

    def __init__(
        self,
        window: int = config.ZSCORE_WINDOW,
        threshold: float = config.ZSCORE_THRESHOLD,
        min_samples: int = config.ZSCORE_MIN_SAMPLES,
        min_std: float = 1e-3,
    ) -> None:
        if window < 2:
            raise ValueError("La fenêtre doit contenir au moins 2 échantillons")
        self.window: deque[float] = deque(maxlen=window)
        self.threshold = threshold
        self.min_samples = max(2, min_samples)
        # Plancher d'écart-type : évite une division par zéro si le signal
        # est parfaitement constant.
        self.min_std = min_std

    def score(self, value: float) -> float:
        """Calcule le score z de ``value`` sans modifier la fenêtre."""
        n = len(self.window)
        if n < self.min_samples:
            return 0.0
        mean = sum(self.window) / n
        # Écart-type d'échantillon (n - 1) : estimation non biaisée de la variance.
        variance = sum((x - mean) ** 2 for x in self.window) / (n - 1)
        std = max(math.sqrt(variance), self.min_std)
        return (value - mean) / std

    def update(self, value: float) -> tuple[float, bool]:
        """Évalue ``value`` puis l'ajoute à la fenêtre si elle est normale.

        Retourne ``(score_z, est_anormale)``. Pendant le préchauffage
        (moins de ``min_samples`` valeurs), aucune anomalie n'est signalée.
        """
        z = self.score(value)
        is_anomaly = abs(z) > self.threshold
        if not is_anomaly:
            self.window.append(value)
        return z, is_anomaly


@dataclass
class AnomalyResult:
    """Résultat de l'analyse d'un échantillon."""

    z_temperature: float
    z_humidity: float
    z_pressure: float
    anomaly: bool
    reasons: list[str] = field(default_factory=list)

    @property
    def reason(self) -> str:
        return "; ".join(self.reasons)


class AnomalyEngine:
    """Regroupe un détecteur par grandeur et les seuils fixes de sécurité."""

    def __init__(
        self,
        window: int = config.ZSCORE_WINDOW,
        threshold: float = config.ZSCORE_THRESHOLD,
        min_samples: int = config.ZSCORE_MIN_SAMPLES,
        temp_max: float = config.TEMP_MAX_C,
        humidity_max: float = config.HUMIDITY_MAX_PCT,
    ) -> None:
        self.detectors = {
            name: ZScoreDetector(window, threshold, min_samples)
            for name in ("temperature", "humidity", "pressure")
        }
        self.temp_max = temp_max
        self.humidity_max = humidity_max

    def analyze(self, temperature: float, humidity: float, pressure: float) -> AnomalyResult:
        values = {"temperature": temperature, "humidity": humidity, "pressure": pressure}
        labels = {"temperature": "température", "humidity": "humidité", "pressure": "pression"}
        scores: dict[str, float] = {}
        reasons: list[str] = []

        for name, value in values.items():
            z, is_anomaly = self.detectors[name].update(value)
            scores[name] = z
            if is_anomaly:
                reasons.append(f"{labels[name]} : score z {z:+.2f}")

        # Seuils fixes de sécurité
        if temperature > self.temp_max:
            reasons.append(f"température > {self.temp_max:g} °C")
        if humidity > self.humidity_max:
            reasons.append(f"humidité > {self.humidity_max:g} %")

        return AnomalyResult(
            z_temperature=round(scores["temperature"], 3),
            z_humidity=round(scores["humidity"], 3),
            z_pressure=round(scores["pressure"], 3),
            anomaly=bool(reasons),
            reasons=reasons,
        )

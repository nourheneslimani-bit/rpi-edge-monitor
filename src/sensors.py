"""Lecture des capteurs : BME280 (I2C) et PIR HC-SR501 (GPIO).

En mode SIMULATION, les bibliothèques matérielles (smbus2, RPi.bme280,
gpiozero) ne sont jamais importées : un générateur de valeurs réalistes,
avec des pics injectés de temps en temps, les remplace.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field

from . import config


@dataclass
class Reading:
    """Un échantillon complet issu des capteurs."""

    temperature: float   # °C
    humidity: float      # % HR
    pressure: float      # hPa
    presence: bool       # True si le PIR détecte un mouvement
    timestamp: float = field(default_factory=time.time)


class HardwareSensors:
    """Capteurs réels branchés sur le Raspberry Pi."""

    def __init__(self) -> None:
        # Imports locaux : uniquement disponibles sur le Raspberry Pi.
        import bme280
        import smbus2
        from gpiozero import MotionSensor

        self._bme280 = bme280
        self._bus = smbus2.SMBus(config.I2C_BUS)
        self._address = config.BME280_ADDRESS
        # Lecture des coefficients de calibration (une seule fois).
        self._calibration = bme280.load_calibration_params(self._bus, self._address)
        self._pir = MotionSensor(config.PIR_PIN)

    def read(self) -> Reading:
        data = self._bme280.sample(self._bus, self._address, self._calibration)
        return Reading(
            temperature=round(data.temperature, 2),
            humidity=round(data.humidity, 2),
            pressure=round(data.pressure, 2),
            presence=bool(self._pir.motion_detected),
        )

    def close(self) -> None:
        self._pir.close()
        self._bus.close()


class SimulatedSensors:
    """Générateur de mesures réalistes pour tester sans carte.

    - température : ~22 °C avec une lente oscillation et un léger bruit ;
    - humidité : ~45 % ;
    - pression : ~1013 hPa ;
    - présence : passages aléatoires de quelques échantillons ;
    - pics : avec une probabilité ``spike_probability``, une grandeur
      reçoit un écart brutal pour vérifier la détection d'anomalies.
    """

    def __init__(self, spike_probability: float = 0.02, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self._spike_probability = spike_probability
        self._t = 0
        self._presence_left = 0

    def read(self) -> Reading:
        self._t += 1
        rng = self._rng

        temperature = 22.0 + 1.5 * math.sin(self._t / 1800.0) + rng.gauss(0, 0.1)
        humidity = 45.0 + 3.0 * math.sin(self._t / 2400.0) + rng.gauss(0, 0.4)
        pressure = 1013.0 + 0.8 * math.sin(self._t / 3600.0) + rng.gauss(0, 0.15)

        # Injection d'un pic sur une grandeur choisie au hasard.
        if rng.random() < self._spike_probability:
            choice = rng.choice(("temperature", "humidity", "pressure"))
            if choice == "temperature":
                temperature += rng.uniform(6.0, 15.0)
            elif choice == "humidity":
                humidity += rng.uniform(15.0, 40.0)
            else:
                pressure -= rng.uniform(8.0, 20.0)

        # Présence : une personne passe de temps en temps.
        if self._presence_left > 0:
            self._presence_left -= 1
        elif rng.random() < 0.05:
            self._presence_left = rng.randint(2, 6)

        return Reading(
            temperature=round(temperature, 2),
            humidity=round(min(humidity, 100.0), 2),
            pressure=round(pressure, 2),
            presence=self._presence_left > 0,
        )

    def close(self) -> None:
        pass


def create_sensors():
    """Retourne les capteurs adaptés au mode courant (réel ou simulation)."""
    if config.SIMULATION:
        return SimulatedSensors()
    return HardwareSensors()

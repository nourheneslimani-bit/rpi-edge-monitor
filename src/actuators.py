"""Actionneurs d'alerte : LED (GPIO27) et buzzer actif (GPIO22).

En mode SIMULATION, les alertes sont simplement journalisées.
"""

from __future__ import annotations

import logging

from . import config

log = logging.getLogger(__name__)


class HardwareAlerter:
    """Pilote la LED et le buzzer via gpiozero."""

    def __init__(self) -> None:
        from gpiozero import LED, Buzzer  # import local : Raspberry Pi uniquement

        self._led = LED(config.LED_PIN)
        self._buzzer = Buzzer(config.BUZZER_PIN)

    def set_alert(self, active: bool) -> None:
        """Allume la LED et fait biper le buzzer si ``active`` est vrai."""
        if active:
            self._led.on()
            # background=True : les bips n'interrompent pas l'acquisition.
            self._buzzer.beep(
                on_time=config.BUZZER_ON_S,
                off_time=config.BUZZER_OFF_S,
                n=config.BUZZER_BEEPS,
                background=True,
            )
        else:
            self._led.off()

    def close(self) -> None:
        self._led.off()
        self._buzzer.off()
        self._led.close()
        self._buzzer.close()


class SimulatedAlerter:
    """Remplace la LED et le buzzer par des messages dans le journal."""

    def __init__(self) -> None:
        self.active = False

    def set_alert(self, active: bool) -> None:
        if active and not self.active:
            log.warning("[SIMULATION] LED ON + bip buzzer x%d", config.BUZZER_BEEPS)
        elif not active and self.active:
            log.info("[SIMULATION] LED OFF")
        self.active = active

    def close(self) -> None:
        self.active = False


def create_alerter():
    """Retourne l'actionneur adapté au mode courant (réel ou simulation)."""
    if config.SIMULATION:
        return SimulatedAlerter()
    return HardwareAlerter()

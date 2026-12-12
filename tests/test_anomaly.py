"""Tests de la détection d'anomalies (score z + seuils fixes)."""

import random

import pytest

from src.anomaly import AnomalyEngine, ZScoreDetector


def warm_up(detector, n=60, mean=22.0, sigma=0.1, seed=0):
    rng = random.Random(seed)
    for _ in range(n):
        detector.update(rng.gauss(mean, sigma))


def test_pas_d_anomalie_pendant_le_prechauffage():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    for value in (20.0, 50.0, -10.0):
        z, anomaly = det.update(value)
        assert z == 0.0
        assert anomaly is False


def test_valeur_normale_non_signalee():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    warm_up(det)
    z, anomaly = det.update(22.05)
    assert abs(z) < 3
    assert anomaly is False


def test_pic_detecte():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    warm_up(det)
    z, anomaly = det.update(30.0)
    assert z > 3
    assert anomaly is True


def test_baisse_brutale_detectee():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    warm_up(det, mean=1013.0, sigma=0.2)
    z, anomaly = det.update(995.0)
    assert z < -3
    assert anomaly is True


def test_anomalie_non_ajoutee_a_la_fenetre():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    warm_up(det)
    before = list(det.window)
    det.update(40.0)
    assert list(det.window) == before


def test_valeur_normale_ajoutee_a_la_fenetre():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    warm_up(det)
    det.update(22.0)
    assert det.window[-1] == 22.0


def test_fenetre_glissante_bornee():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    warm_up(det, n=200)
    assert len(det.window) == 60


def test_signal_constant_sans_division_par_zero():
    det = ZScoreDetector(window=60, threshold=3, min_samples=10)
    for _ in range(20):
        det.update(25.0)
    z, anomaly = det.update(25.0)
    assert z == 0.0 and anomaly is False
    z, anomaly = det.update(26.0)
    assert anomaly is True


def test_fenetre_trop_petite_refusee():
    with pytest.raises(ValueError):
        ZScoreDetector(window=1)


def test_moteur_un_detecteur_par_grandeur():
    engine = AnomalyEngine(min_samples=10)
    rng = random.Random(1)
    for _ in range(60):
        engine.analyze(22 + rng.gauss(0, 0.1), 45 + rng.gauss(0, 0.4), 1013 + rng.gauss(0, 0.15))
    # Pic uniquement sur la pression
    result = engine.analyze(22.0, 45.0, 990.0)
    assert result.anomaly is True
    assert result.z_pressure < -3
    assert abs(result.z_temperature) < 3
    assert abs(result.z_humidity) < 3
    assert "pression" in result.reason


def test_seuil_fixe_temperature():
    engine = AnomalyEngine(min_samples=10)
    # Préchauffage non terminé : seul le seuil fixe peut déclencher.
    result = engine.analyze(36.0, 45.0, 1013.0)
    assert result.anomaly is True
    assert "température > 35" in result.reason


def test_seuil_fixe_humidite():
    engine = AnomalyEngine(min_samples=10)
    result = engine.analyze(22.0, 85.0, 1013.0)
    assert result.anomaly is True
    assert "humidité > 80" in result.reason


def test_mesures_normales_sans_alerte():
    engine = AnomalyEngine(min_samples=10)
    result = engine.analyze(22.0, 45.0, 1013.0)
    assert result.anomaly is False
    assert result.reason == ""

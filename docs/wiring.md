# Câblage détaillé

> Numérotation : **broche physique** = position sur le connecteur 40 broches,
> **BCM** = numéro GPIO utilisé dans le code (`src/config.py`).
> Le brochage est identique sur Raspberry Pi 4 et Raspberry Pi 5.

## Vue d'ensemble du connecteur (extrait)

```
                3V3  (1) (2)  5V
   SDA  GPIO2 ──────  (3) (4)  5V
   SCL  GPIO3 ──────  (5) (6)  GND
                     (7) (8)
                GND  (9) (10)
  PIR  GPIO17 ────── (11) (12)
  LED  GPIO27 ────── (13) (14) GND
  BUZ  GPIO22 ────── (15) (16)
```

## BME280 (I2C, adresse 0x76)

| Broche BME280 | Raspberry Pi | Broche physique | BCM |
|---|---|---|---|
| VIN / VCC | 3,3 V | **1** | — |
| GND | GND | **6** | — |
| SDA | SDA1 | **3** | GPIO2 |
| SCL | SCL1 | **5** | GPIO3 |
| SDO (si présent) | GND | — | — |

- **SDO à la masse → adresse 0x76** (SDO au 3,3 V → 0x77 : modifier `BME280_ADDRESS`).
- Alimenter le module en **3,3 V** (certains modules acceptent 5 V grâce à un régulateur, mais le 3,3 V est toujours sûr).
- Vérification : `i2cdetect -y 1` doit afficher `76`.

## PIR HC-SR501

| Broche PIR | Raspberry Pi | Broche physique | BCM |
|---|---|---|---|
| VCC | 5 V | **2** | — |
| OUT | GPIO17 | **11** | GPIO17 |
| GND | GND | **9** | — |

- Le HC-SR501 est alimenté en 5 V mais sa sortie est en **3,3 V** : compatible avec les GPIO.
- Potentiomètres : **Sx** = sensibilité (portée), **Tx** = durée de maintien. Cavalier en mode **H** (redéclenchement).
- Prévoir **~60 s de stabilisation** après la mise sous tension.

## LED d'alerte

| Élément | Raspberry Pi | Broche physique | BCM |
|---|---|---|---|
| Anode (+, patte longue) → résistance 220 Ω | GPIO27 | **13** | GPIO27 |
| Cathode (−, patte courte) | GND | **14** | — |

Courant ≈ (3,3 V − 2 V) / 220 Ω ≈ **6 mA**, bien en dessous de la limite d'une broche GPIO.

## Buzzer actif

| Broche buzzer | Raspberry Pi | Broche physique | BCM |
|---|---|---|---|
| + (patte longue) | GPIO22 | **15** | GPIO22 |
| − | GND | **20** | — |

- Utiliser un **buzzer actif** (il oscille seul quand il est alimenté ; un buzzer passif nécessiterait un signal PWM).
- Choisir un modèle **3,3 V**. Pour un buzzer 5 V ou gourmand (> 15 mA), passer par un **transistor NPN** (ex. 2N2222 : base via 1 kΩ sur GPIO22, collecteur au buzzer, émetteur à GND, buzzer alimenté en 5 V) et une diode de roue libre si nécessaire.

## Précautions

1. Câbler **Raspberry Pi éteint**.
2. Ne jamais appliquer de 5 V sur une broche GPIO.
3. Vérifier les masses communes (toutes les GND reliées).

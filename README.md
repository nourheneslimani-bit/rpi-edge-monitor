# 🌡️ RPi Edge Monitor

**Station de surveillance environnementale embarquée sur Raspberry Pi**, avec **détection d'anomalies exécutée en local** (edge computing) et **tableau de bord web** en temps réel.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-4%20%7C%205-c51a4a)
![Flask](https://img.shields.io/badge/Flask-3.x-black)
![License](https://img.shields.io/badge/licence-MIT-green)

---

## 📋 Sommaire

- [Description](#-description)
- [Architecture](#-architecture)
- [Matériel](#-matériel)
- [Câblage](#-câblage)
- [Installation](#-installation-sur-le-raspberry-pi)
- [Lancement](#-lancement)
- [Mode simulation (PC Windows)](#-mode-simulation-pc-windows-sans-carte)
- [API REST](#-api-rest)
- [Tests](#-tests)
- [Structure du projet](#-structure-du-projet)
- [Pistes d'amélioration](#-pistes-damélioration)
- [Auteure](#-auteure)

---

## 📝 Description

Toutes les **2 secondes**, la station :

1. lit la **température**, l'**humidité** et la **pression** (BME280, I2C) ainsi que la **présence** (PIR HC-SR501) ;
2. calcule un **score z** pour chaque grandeur sur une **fenêtre glissante de 60 échantillons** et signale une anomalie si **|z| > 3** ;
3. applique des **seuils fixes de sécurité** : **température > 35 °C** ou **humidité > 80 %** ;
4. en cas d'anomalie, **allume la LED** et **fait biper le buzzer** ;
5. enregistre chaque mesure dans une base **SQLite** ;
6. publie les données sur un **tableau de bord Flask** (cartes temps réel, graphiques Chart.js, liste des alertes) et une **API REST**.

> Tout le traitement est fait **sur la carte**, sans dépendance au cloud : la détection fonctionne même sans connexion Internet.

### Détection d'anomalies

| Élément | Valeur |
|---|---|
| Méthode | Score z : `z = (x − moyenne) / écart-type` |
| Fenêtre glissante | **60 échantillons** (≈ 2 min) |
| Seuil | **\|z\| > 3** |
| Détecteurs | **un par grandeur** (température, humidité, pression) |
| Préchauffage | 30 échantillons avant les premières alertes par score z |
| Mise à jour | les **valeurs anormales ne sont pas ajoutées** à la fenêtre |
| Seuils fixes | **T > 35 °C**, **H > 80 %** (actifs dès le démarrage) |

> ℹ️ Sur un bruit gaussien, un seuil à 3σ donne environ 0,3 % de faux positifs par grandeur. C'est le compromis classique entre sensibilité et fausses alertes ; voir les [pistes d'amélioration](#-pistes-damélioration).

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Capteurs
        BME[BME280<br/>I2C 0x76]
        PIR[PIR HC-SR501<br/>GPIO17]
    end
    subgraph RPi["Raspberry Pi (Python)"]
        ACQ[Thread d'acquisition<br/>toutes les 2 s]
        AD[Détection d'anomalies<br/>score z + seuils]
        DB[(SQLite<br/>data/monitor.db)]
        WEB[Serveur Flask<br/>API REST + tableau de bord]
    end
    subgraph Actionneurs
        LED[LED<br/>GPIO27]
        BUZ[Buzzer<br/>GPIO22]
    end
    BME --> ACQ
    PIR --> ACQ
    ACQ --> AD
    AD -->|anomalie| LED
    AD -->|anomalie| BUZ
    AD --> DB
    DB --> WEB
    WEB -->|HTTP :5000| NAV[Navigateur]
```

Version texte :

```
 BME280 (I2C) ─┐                         ┌─► LED (GPIO27)
               ├─► Acquisition ─► Détection ─┤
 PIR (GPIO17) ─┘     (2 s)      (score z)  └─► Buzzer (GPIO22)
                                    │
                                    ▼
                               SQLite ─► Flask ─► Navigateur (:5000)
```

Le programme principal (`src/main.py`) lance **un thread d'acquisition** (lecture → détection → alerte → stockage) et **le serveur web Flask** dans le thread principal.

---

## 🔧 Matériel

| Composant | Rôle | Quantité |
|---|---|---|
| **Raspberry Pi 4 ou 5** (+ alimentation officielle, carte microSD) | Unité de calcul | 1 |
| **BME280** (module I2C) | Température, humidité, pression | 1 |
| **HC-SR501** | Détection de présence (PIR) | 1 |
| **LED** 5 mm (rouge) | Voyant d'alerte | 1 |
| **Résistance 220 Ω** | Limitation du courant de la LED | 1 |
| **Buzzer actif** 3,3 V | Alerte sonore | 1 |
| Plaque d'essai + câbles Dupont | Montage | — |

---

## 🔌 Câblage

| Composant | Broche composant | Broche physique Pi | GPIO (BCM) |
|---|---|---|---|
| **BME280** | VCC | **1** (3,3 V) | — |
| | GND | **6** (GND) | — |
| | SDA | **3** | **GPIO2** (SDA1) |
| | SCL | **5** | **GPIO3** (SCL1) |
| **PIR HC-SR501** | VCC | **2** (5 V) | — |
| | OUT | **11** | **GPIO17** |
| | GND | **9** (GND) | — |
| **LED** (+ 220 Ω en série) | Anode (+) | **13** | **GPIO27** |
| | Cathode (−) | **14** (GND) | — |
| **Buzzer actif** | + | **15** | **GPIO22** |
| | − | **20** (GND) | — |

📄 Détails, précautions et schéma du connecteur : **[docs/wiring.md](docs/wiring.md)**.

📷 Les **photos du montage** sont à placer dans **[docs/photos/](docs/photos/)** (par exemple `docs/photos/montage.jpg`), puis à référencer ici :

```markdown
![Montage](docs/photos/montage.jpg)
```

---

## ⚙️ Installation sur le Raspberry Pi

### 1. Activer l'I2C

```bash
sudo raspi-config
# Interface Options → I2C → Yes, puis redémarrer
sudo reboot
```

Vérifier que le BME280 est détecté à l'adresse **0x76** :

```bash
sudo apt install -y i2c-tools
i2cdetect -y 1
```

### 2. Cloner le dépôt

```bash
cd ~
git clone https://github.com/nourheneslimani-bit/rpi-edge-monitor.git
cd rpi-edge-monitor
```

### 3. Créer l'environnement virtuel et installer les dépendances

```bash
sudo apt install -y python3-venv python3-lgpio
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> 💡 L'option `--system-site-packages` permet d'utiliser `lgpio` fourni par Raspberry Pi OS, **nécessaire à gpiozero sur le Raspberry Pi 5**.

Les bibliothèques matérielles (`gpiozero`, `smbus2`, `RPi.bme280`) ne sont installées que sur une architecture ARM (marqueurs dans `requirements.txt`) et **ne sont importées qu'en dehors du mode simulation**.

---

## ▶️ Lancement

### Lancement manuel (matériel réel)

```bash
source .venv/bin/activate
python -m src.main
```

Puis ouvrir **http://\<adresse-ip-du-pi\>:5000** depuis un navigateur du réseau local (`hostname -I` donne l'adresse).

### Lancement automatique au démarrage (systemd)

```bash
sudo cp deploy/rpi-edge-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now rpi-edge-monitor
```

Commandes utiles :

| Action | Commande |
|---|---|
| État du service | `systemctl status rpi-edge-monitor` |
| Journal en direct | `journalctl -u rpi-edge-monitor -f` |
| Redémarrer | `sudo systemctl restart rpi-edge-monitor` |
| Désactiver | `sudo systemctl disable --now rpi-edge-monitor` |

> Adapter `User`, `WorkingDirectory` et `ExecStart` dans le fichier `.service` si le dépôt n'est pas dans `/home/pi/rpi-edge-monitor`.

### Configuration par variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `SIMULATION` | `0` | `1` = capteurs et actionneurs simulés |
| `SAMPLE_PERIOD_S` | `2.0` | Période d'acquisition (s) |
| `BME280_ADDRESS` | `0x76` | Adresse I2C du BME280 |
| `ZSCORE_WINDOW` | `60` | Taille de la fenêtre glissante |
| `ZSCORE_THRESHOLD` | `3.0` | Seuil du score z |
| `TEMP_MAX_C` | `35.0` | Seuil fixe de température |
| `HUMIDITY_MAX_PCT` | `80.0` | Seuil fixe d'humidité |
| `DB_PATH` | `data/monitor.db` | Chemin de la base SQLite |
| `WEB_PORT` | `5000` | Port du serveur web |

---

## 💻 Mode simulation (PC Windows, sans carte)

Le mode simulation génère des **valeurs réalistes** (≈ 22 °C, 45 %, 1013 hPa avec bruit et lente dérive), des **passages devant le PIR** et **injecte des pics de temps en temps** pour tester la détection. La LED et le buzzer sont remplacés par des messages dans la console.

**PowerShell :**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SIMULATION = "1"
python -m src.main
```

**Linux / macOS / Git Bash :**

```bash
python3 -m venv .venv && source .venv/bin/activate   # Git Bash : source .venv/Scripts/activate
pip install -r requirements.txt
SIMULATION=1 python -m src.main
```

Ouvrir ensuite **http://localhost:5000**. Arrêt : **Ctrl + C**.

---

## 🌐 API REST

| Méthode | Route | Paramètres | Réponse |
|---|---|---|---|
| GET | `/api/latest` | — | Dernière mesure (404 si aucune) |
| GET | `/api/history` | `limit` (défaut 300, max 5000) | Mesures, de la plus ancienne à la plus récente |
| GET | `/api/alerts` | `limit` (défaut 50, max 1000) | Anomalies, de la plus récente à la plus ancienne |

Exemple de réponse de `/api/latest` :

```json
{
  "id": 122,
  "timestamp": "2026-12-12T21:17:41+00:00",
  "temperature": 22.49,
  "humidity": 46.05,
  "pressure": 1012.93,
  "z_temperature": 0.442,
  "z_humidity": 1.13,
  "z_pressure": -1.151,
  "anomaly": false,
  "reason": "",
  "presence": false
}
```

Les horodatages sont en **UTC (ISO 8601)** ; le tableau de bord les affiche à l'heure locale.

---

## 🧪 Tests

```bash
pytest -v
```

| Fichier | Contenu |
|---|---|
| `tests/test_anomaly.py` | Score z, fenêtre glissante, exclusion des anomalies, seuils fixes |
| `tests/test_storage.py` | Insertion, historique, filtrage des alertes, persistance, accès concurrent |
| `tests/test_web.py` | Routes de l'API REST et page du tableau de bord |

---

## 📁 Structure du projet

```
rpi-edge-monitor/
├── src/
│   ├── config.py        # Configuration (broches, seuils, chemins)
│   ├── sensors.py       # BME280 + PIR, et simulateur
│   ├── anomaly.py       # Détection d'anomalies (score z + seuils)
│   ├── actuators.py     # LED + buzzer (ou simulation)
│   ├── storage.py       # Base SQLite
│   ├── web.py           # Flask : tableau de bord + API REST
│   ├── main.py          # Thread d'acquisition + serveur web
│   ├── templates/       # Page HTML
│   └── static/          # CSS + JavaScript (Chart.js)
├── tests/               # Tests unitaires pytest
├── deploy/
│   └── rpi-edge-monitor.service   # Service systemd
├── docs/
│   ├── wiring.md        # Câblage détaillé
│   └── photos/          # Photos du montage
├── data/                # Base SQLite (non versionnée)
├── requirements.txt
├── LICENSE
└── README.md
```

---

## 🚀 Pistes d'amélioration

- 🌲 **IsolationForest** (scikit-learn) : détection **multivariée** (température, humidité et pression ensemble), plus robuste que trois scores z indépendants ; modèle entraîné hors ligne puis exécuté sur le Pi.
- 📡 **MQTT** (Mosquitto + paho-mqtt) : publier mesures et alertes vers d'autres équipements, Home Assistant ou Node-RED.
- ☁️ **Cloud** (InfluxDB + Grafana, AWS IoT, ThingSpeak…) : historique long terme et supervision à distance, en gardant la détection en local.
- 🔕 **Réduction des fausses alertes** : confirmation sur plusieurs échantillons consécutifs, hystérésis, score z robuste (médiane / MAD).
- 🔄 **Réadaptation** : réinitialiser la fenêtre après un changement de niveau durable (une valeur anormale n'entrant jamais dans la fenêtre, une dérive lente et réelle peut sinon rester signalée).
- 📲 **Notifications** (Telegram, e-mail) et **écran OLED** local.
- 🗄️ **Rotation de la base** SQLite (suppression des mesures anciennes) pour préserver la carte microSD.

---

## 👩‍🎓 Auteure

**Nourhene Slimani**, élève ingénieure en **Génie Mécatronique** à l'**ENICarthage** (École Nationale d'Ingénieurs de Carthage).

---

## 📄 Licence

Projet distribué sous licence **MIT**. Voir [LICENSE](LICENSE).

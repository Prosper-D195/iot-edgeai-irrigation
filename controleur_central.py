import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import joblib
import paho.mqtt.client as mqtt
import pandas as pd

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC_CAPTEURS = "parcelle/capteurs"
TOPIC_POMPE = "parcelle/pompe"
DUREE_ARROSAGE_SEC = 30
FEATURES = ["humidite_sol", "temperature_air", "ensoleillement"]

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "modele_irrigation.pkl"
LOG_PATH = BASE_DIR / "historique_irrigation.csv"


def initialiser_log(log_file: Path) -> None:
    if not log_file.exists():
        with log_file.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "timestamp_mesure",
                    "timestamp_decision",
                    "humidite_sol",
                    "temperature_air",
                    "ensoleillement",
                    "prediction_ia",
                    "source_decision",
                    "etat_pompe",
                    "duree_sec",
                ]
            )


def journaliser_decision(log_file: Path, row: list) -> None:
    with log_file.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(row)


def evaluer_decision(
    modele,
    humidite_sol: float,
    temperature_air: float,
    ensoleillement: float,
) -> tuple[dict, int, str]:
    # 1. Règles de sécurité prioritaires
    if humidite_sol > 75.0:
        return {"etat": "OFF"}, 0, "SECURITE_URGENCE_HUMIDITE"

    if temperature_air > 38.0 and ensoleillement > 800.0 and humidite_sol >= 15.0:
        return {"etat": "OFF"}, 0, "SECURITE_PROTECTION_EVAPORATION"

    # 2. Décision Edge AI
    entree_df = pd.DataFrame(
        [[humidite_sol, temperature_air, ensoleillement]],
        columns=FEATURES,
    )
    prediction = int(modele.predict(entree_df)[0])

    if prediction == 1:
        return {"etat": "ON", "duree_sec": DUREE_ARROSAGE_SEC}, 1, "EDGE_AI_ARROSER"
    return {"etat": "OFF"}, 0, "EDGE_AI_NE_PAS_ARROSER"


def executer_controleur() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Modèle introuvable : {MODEL_PATH}. Lancez d'abord 'python entrainer_modele.py'."
        )

    initialiser_log(LOG_PATH)
    modele = joblib.load(MODEL_PATH)

    def on_connect(client, userdata, flags, reason_code, properties=None):
        print(f"Contrôleur connecté au broker ({reason_code}). Abonnement à '{TOPIC_CAPTEURS}'...")
        client.subscribe(TOPIC_CAPTEURS, qos=1)

    def on_message(client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode("utf-8"))
            ts_mesure = str(data.get("timestamp", datetime.now(timezone.utc).isoformat()))
            humidite = float(data["humidite_sol"])
            temperature = float(data["temperature_air"])
            soleil = float(data["ensoleillement"])

            commande, pred_ia, source = evaluer_decision(modele, humidite, temperature, soleil)
            ts_decision = datetime.now(timezone.utc).isoformat()

            client.publish(TOPIC_POMPE, json.dumps(commande), qos=1)
            journaliser_decision(
                LOG_PATH,
                [
                    ts_mesure,
                    ts_decision,
                    humidite,
                    temperature,
                    soleil,
                    pred_ia,
                    source,
                    commande["etat"],
                    commande.get("duree_sec", 0),
                ],
            )

            print(
                f"[{humidite:5.1f}% | {temperature:4.1f}°C | {soleil:5.1f} W/m²] "
                f"-> {json.dumps(commande)} ({source})"
            )
        except Exception as exc:
            print(f"Erreur lors du traitement du message : {exc}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    print(f"Contrôleur central démarré sur {MQTT_BROKER}:{MQTT_PORT} (Ctrl+C pour arrêter)")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nArrêt du contrôleur central.")
    finally:
        client.disconnect()


if __name__ == "__main__":
    executer_controleur()
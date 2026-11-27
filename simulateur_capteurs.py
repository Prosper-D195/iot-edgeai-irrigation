from datetime import datetime, timezone
import json
import os
import random
import time
import paho.mqtt.client as mqtt

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC_CAPTEURS = "parcelle/capteurs"
INTERVALLE_SEC = float(os.getenv("INTERVALLE_SEC", "3.0"))


def generer_mesure(humidite_courante: float, temp_courante: float, soleil_courant: float) -> tuple[dict, float, float, float]:
    # Évolution graduelle réaliste autour des valeurs courantes
    nouvelle_humidite = round(max(0.0, min(100.0, humidite_courante + random.uniform(-4.0, 3.0))), 2)
    nouvelle_temp = round(max(15.0, min(45.0, temp_courante + random.uniform(-1.5, 1.5))), 2)
    nouveau_soleil = round(max(0.0, min(1000.0, soleil_courant + random.uniform(-90.0, 90.0))), 1)

    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "humidite_sol": nouvelle_humidite,
        "temperature_air": nouvelle_temp,
        "ensoleillement": nouveau_soleil,
    }
    return payload, nouvelle_humidite, nouvelle_temp, nouveau_soleil


def executer_simulateur() -> None:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()

    humidite = 42.0
    temperature = 28.0
    soleil = 520.0

    print(f"Simulateur connecté à {MQTT_BROKER}:{MQTT_PORT} -> topic '{TOPIC_CAPTEURS}' (Ctrl+C pour arrêter)")
    try:
        while True:
            mesure, humidite, temperature, soleil = generer_mesure(humidite, temperature, soleil)
            client.publish(TOPIC_CAPTEURS, json.dumps(mesure), qos=1)
            print("Publié :", json.dumps(mesure))
            time.sleep(INTERVALLE_SEC)
    except KeyboardInterrupt:
        print("\nArrêt du simulateur capteurs.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    executer_simulateur()
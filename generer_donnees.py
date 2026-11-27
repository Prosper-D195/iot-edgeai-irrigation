from pathlib import Path
import numpy as np
import pandas as pd


def generer_dataset(n_samples: int = 2000, seed: int = 42, output_path: Path | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # Plages alignées sur le cahier des charges
    humidite_sol = np.round(rng.uniform(5.0, 95.0, size=n_samples), 2)
    temperature_air = np.round(rng.uniform(15.0, 45.0, size=n_samples), 2)
    ensoleillement = np.round(rng.uniform(0.0, 1000.0, size=n_samples), 1)

    # Règle de labellisation réaliste pour l'entraînement :
    # - Jamais arroser si humidite_sol > 75 % (risque d'asphyxie)
    # - Éviter d'arroser si temperature_air > 38 °C et ensoleillement > 800 W/m² (sauf sol très sec < 15 %)
    # - Sinon, arroser plus volontiers quand le sol est sec (< 40 %) ou moyennement sec (< 55 %) avec chaleur/soleil
    besoin_eau = (
        ((humidite_sol < 20.0) & ~((temperature_air > 38.0) & (ensoleillement > 800.0)))
        | ((humidite_sol < 45.0) & (temperature_air >= 22.0) & (ensoleillement >= 250.0) & ~((temperature_air > 38.0) & (ensoleillement > 800.0)))
        | ((humidite_sol < 30.0) & (temperature_air >= 18.0) & ~((temperature_air > 38.0) & (ensoleillement > 800.0)))
    )

    # Légère variabilité réaliste aux frontières (bruit de 3 %) tout en respectant humidite_sol > 75 %
    bruit = rng.random(size=n_samples) < 0.03
    arroser = np.where(bruit, ~besoin_eau, besoin_eau)
    arroser = np.where(humidite_sol > 75.0, 0, arroser.astype(int))

    df = pd.DataFrame(
        {
            "humidite_sol": humidite_sol,
            "temperature_air": temperature_air,
            "ensoleillement": ensoleillement,
            "arroser": arroser,
        }
    )

    target_file = output_path or (Path(__file__).resolve().parent / "dataset_irrigation.csv")
    df.to_csv(target_file, index=False)
    return df


if __name__ == "__main__":
    df_gen = generer_dataset()
    print(f"Dataset généré : {len(df_gen)} lignes -> dataset_irrigation.csv")
    print(df_gen["arroser"].value_counts().rename({0: "NE_PAS_ARROSER (0)", 1: "ARROSER (1)"}))
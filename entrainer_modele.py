from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

FEATURES = ["humidite_sol", "temperature_air", "ensoleillement"]
TARGET = "arroser"


def entrainer_modele(
    dataset_path: Path | None = None,
    model_path: Path | None = None,
) -> RandomForestClassifier:
    base_dir = Path(__file__).resolve().parent
    data_file = dataset_path or (base_dir / "dataset_irrigation.csv")
    out_file = model_path or (base_dir / "modele_irrigation.pkl")

    df = pd.read_csv(data_file)
    X = df[FEATURES]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    modele = RandomForestClassifier(
        n_estimators=50,
        max_depth=8,
        random_state=42,
        n_jobs=-1,
    )
    modele.fit(X_train, y_train)

    y_pred = modele.predict(X_test)
    precision = accuracy_score(y_test, y_pred)
    print(f"Précision sur jeu de test : {precision:.2%}")
    print(classification_report(y_test, y_pred, target_names=["NE_PAS_ARROSER (0)", "ARROSER (1)"]))

    joblib.dump(modele, out_file)
    print(f"Modèle sauvegardé dans : {out_file}")
    return modele


if __name__ == "__main__":
    entrainer_modele()
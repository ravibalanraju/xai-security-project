from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATASET_PATH = PROJECT_DIR / "data" / "dataset.csv"
MODEL_PATH = BASE_DIR / "model.pkl"


def train_model() -> Path:
    data = pd.read_csv(DATASET_PATH)

    X = data.drop(columns=["label"])
    y = data["label"]

    model = RandomForestClassifier(random_state=42)
    model.fit(X, y)

    joblib.dump(model, MODEL_PATH)
    print(f"Model trained and saved to {MODEL_PATH}")
    return MODEL_PATH


if __name__ == "__main__":
    train_model()

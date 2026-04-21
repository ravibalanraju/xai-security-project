from pathlib import Path
import sys

from flask import Flask, jsonify, request
import joblib
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from utils.explain import explain_prediction


FEATURE_COLUMNS = ["login_time", "failed_attempts", "ip_risk", "location_change"]
MODEL_PATH = PROJECT_DIR / "model" / "model.pkl"

app = Flask(__name__)
model = joblib.load(MODEL_PATH)


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    missing_fields = [column for column in FEATURE_COLUMNS if column not in data]

    if missing_fields:
        return jsonify({"error": f"Missing fields: {', '.join(missing_fields)}"}), 400

    df = pd.DataFrame([[data[column] for column in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
    prediction = model.predict(df)[0]
    explanation = explain_prediction(data)

    return jsonify(
        {
            "prediction": int(prediction),
            "message": "Suspicious" if prediction == 1 else "Normal",
            "explanation": explanation,
        }
    )


if __name__ == "__main__":
    app.run(debug=True)

from pathlib import Path
import sys
from collections import deque
from datetime import datetime

from flask import Flask, jsonify, render_template, request


PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from utils.explain import FEATURE_COLUMNS, analyze_security_event


MODEL_PATH = PROJECT_DIR / "model" / "model.pkl"
RECENT_ANALYSES = deque(maxlen=6)
PRESET_SCENARIOS = [
    {
        "name": "Typical Workday",
        "description": "Normal office-hours login from a known IP with no geographic shift.",
        "values": {"login_time": 10, "failed_attempts": 0, "ip_risk": 0, "location_change": 0},
    },
    {
        "name": "After-Hours Brute Force",
        "description": "Off-hours access attempt with repeated failures and multiple anomaly flags.",
        "values": {"login_time": 2, "failed_attempts": 6, "ip_risk": 1, "location_change": 1},
    },
    {
        "name": "Impossible Travel",
        "description": "Known user behavior changes location and IP context in the same session.",
        "values": {"login_time": 22, "failed_attempts": 2, "ip_risk": 1, "location_change": 1},
    },
    {
        "name": "Watchlist Event",
        "description": "Borderline behavior that deserves analyst review but may not be a confirmed attack.",
        "values": {"login_time": 19, "failed_attempts": 2, "ip_risk": 1, "location_change": 0},
    },
]

app = Flask(__name__)


def _coerce_int(value):
    return int(float(value))


def validate_payload(payload):
    errors = {}
    validated = {}

    for column in FEATURE_COLUMNS:
        if column not in payload:
            errors[column] = "This field is required."
            continue

        try:
            validated[column] = _coerce_int(payload[column])
        except (TypeError, ValueError):
            errors[column] = "Value must be numeric."

    if "login_time" in validated and not 0 <= validated["login_time"] <= 23:
        errors["login_time"] = "Login time must be between 0 and 23."
    if "failed_attempts" in validated and not 0 <= validated["failed_attempts"] <= 10:
        errors["failed_attempts"] = "Failed attempts must be between 0 and 10."
    if "ip_risk" in validated and validated["ip_risk"] not in {0, 1}:
        errors["ip_risk"] = "IP risk must be 0 or 1."
    if "location_change" in validated and validated["location_change"] not in {0, 1}:
        errors["location_change"] = "Location change must be 0 or 1."

    return validated, errors


def format_history_item(result):
    return {
        "time": datetime.now().strftime("%H:%M:%S"),
        "message": result["message"],
        "risk_level": result["risk_level"],
        "risk_score": result["risk_score"],
        "summary": result["summary"],
    }


@app.route("/", methods=["GET"])
def index():
    bootstrap = {
        "default_sample": PRESET_SCENARIOS[0]["values"],
        "presets": PRESET_SCENARIOS,
        "recent_analyses": list(RECENT_ANALYSES),
    }
    return render_template("index.html", bootstrap=bootstrap)


@app.route("/predict", methods=["POST"])
def predict():
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict()

    validated, errors = validate_payload(payload or {})
    if errors:
        return jsonify({"error": "Invalid input payload.", "details": errors}), 400

    result = analyze_security_event(validated)
    RECENT_ANALYSES.appendleft(format_history_item(result))
    result["recent_analyses"] = list(RECENT_ANALYSES)

    return jsonify(result)


@app.route("/health", methods=["GET"])
def health():
    return jsonify(
        {
            "status": "ok",
            "model_ready": MODEL_PATH.exists(),
            "recent_analyses": len(RECENT_ANALYSES),
        }
    )


if __name__ == "__main__":
    app.run(debug=True)

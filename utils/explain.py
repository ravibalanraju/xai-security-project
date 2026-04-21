from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
import shap


PROJECT_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_DIR / "model" / "model.pkl"
FEATURE_COLUMNS = ["login_time", "failed_attempts", "ip_risk", "location_change"]
FEATURE_METADATA = {
    "login_time": {
        "label": "Login Time",
        "display": lambda value: f"{int(value):02d}:00",
    },
    "failed_attempts": {
        "label": "Failed Attempts",
        "display": lambda value: f"{int(value)} attempt(s)",
    },
    "ip_risk": {
        "label": "IP Reputation",
        "display": lambda value: "Unknown / risky IP" if int(value) == 1 else "Known IP",
    },
    "location_change": {
        "label": "Location Shift",
        "display": lambda value: "Location changed" if int(value) == 1 else "No unusual location change",
    },
}


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model file not found at {MODEL_PATH}. Run `python main.py train` first."
        )
    return joblib.load(MODEL_PATH)


@lru_cache(maxsize=1)
def load_explainer():
    return shap.TreeExplainer(load_model())


def normalize_input(input_data):
    return {column: int(float(input_data[column])) for column in FEATURE_COLUMNS}


def format_feature_value(feature, value):
    return FEATURE_METADATA[feature]["display"](value)


def _extract_shap_data(shap_result):
    values = np.array(shap_result.values)
    base_values = np.array(shap_result.base_values)

    if values.ndim == 3:
        values = values[0, :, 1]
    elif values.ndim == 2:
        values = values[0]
    else:
        values = np.ravel(values)

    if base_values.ndim >= 2:
        base_value = base_values[0, 1]
    elif base_values.ndim == 1:
        base_value = base_values[0]
    else:
        base_value = float(base_values)

    return values.astype(float), float(base_value)


def determine_risk_level(risk_score):
    if risk_score >= 85:
        return "Critical"
    if risk_score >= 65:
        return "High"
    if risk_score >= 40:
        return "Medium"
    return "Low"


def describe_impact(feature, value, impact):
    direction = "raised" if impact > 0 else "reduced"

    if feature == "login_time":
        if value < 6 or value >= 22:
            reason = f"The login happened during off-hours at {int(value):02d}:00."
        else:
            reason = f"The login happened during a more typical activity window at {int(value):02d}:00."
    elif feature == "failed_attempts":
        if value >= 4:
            reason = f"There were {int(value)} failed attempts before the successful event."
        elif value == 0:
            reason = "No failed login attempts were observed."
        else:
            reason = f"There were only {int(value)} failed attempts, which is relatively limited."
    elif feature == "ip_risk":
        reason = (
            "The source IP is marked as unknown or high risk."
            if int(value) == 1
            else "The source IP appears to be recognized and lower risk."
        )
    else:
        reason = (
            "The login came from a changed or unusual location."
            if int(value) == 1
            else "The login location matches expected behavior."
        )

    return f"{reason} This {direction} the alert score."


def build_reasons(feature_impacts):
    positive_signals = [item for item in feature_impacts if item["impact"] > 0]
    stabilizing_signals = [item for item in feature_impacts if item["impact"] < 0]

    reasons = [item["analysis"] for item in positive_signals[:3]]
    if stabilizing_signals:
        reasons.append(f"Stabilizing signal: {stabilizing_signals[0]['analysis']}")

    if not reasons:
        reasons.append(
            "No feature strongly pushed the alert upward, so the event stayed close to normal behavior."
        )

    return reasons


def build_recommendations(input_data, prediction):
    recommendations = []

    if input_data["failed_attempts"] >= 4:
        recommendations.append("Lock or challenge the account with MFA after repeated failed attempts.")
    if input_data["ip_risk"] == 1:
        recommendations.append("Investigate the source IP and compare it against threat intelligence feeds.")
    if input_data["location_change"] == 1:
        recommendations.append("Verify the user's location, VPN usage, or impossible-travel conditions.")
    if input_data["login_time"] < 6 or input_data["login_time"] >= 22:
        recommendations.append("Review the event against the user's expected schedule for after-hours access.")
    if prediction == 0 and not recommendations:
        recommendations.append("Keep the event in watch mode; the current evidence does not justify escalation.")

    deduped = []
    for item in recommendations:
        if item not in deduped:
            deduped.append(item)

    return deduped[:4]


def build_summary(message, risk_level, feature_impacts):
    leading = [item["label"] for item in feature_impacts if item["impact"] > 0][:2]
    if message == "Suspicious" and leading:
        joined = " and ".join(leading)
        return f"{risk_level} risk alert triggered mainly by {joined.lower()}."
    if message == "Normal":
        return f"{risk_level} risk login event with no dominant high-risk indicators."
    return f"{risk_level} risk event with mixed indicators."


def analyze_security_event(input_data):
    normalized_input = normalize_input(input_data)
    df = pd.DataFrame(
        [[normalized_input[column] for column in FEATURE_COLUMNS]],
        columns=FEATURE_COLUMNS,
    )

    model = load_model()
    explainer = load_explainer()
    suspicious_probability = float(model.predict_proba(df)[0][1])
    prediction = int(model.predict(df)[0])

    shap_result = explainer(df)
    shap_values, base_value = _extract_shap_data(shap_result)

    feature_impacts = []
    for column, impact in zip(FEATURE_COLUMNS, shap_values):
        value = normalized_input[column]
        feature_impacts.append(
            {
                "feature": column,
                "label": FEATURE_METADATA[column]["label"],
                "value": value,
                "display_value": format_feature_value(column, value),
                "impact": float(impact),
                "direction": "raises risk" if impact > 0 else "lowers risk",
                "analysis": describe_impact(column, value, float(impact)),
            }
        )

    feature_impacts.sort(key=lambda item: abs(item["impact"]), reverse=True)
    max_impact = max((abs(item["impact"]) for item in feature_impacts), default=1.0)
    for item in feature_impacts:
        item["impact_strength"] = round((abs(item["impact"]) / max_impact) * 100) if max_impact else 0

    risk_score = round(suspicious_probability * 100)
    risk_level = determine_risk_level(risk_score)
    message = "Suspicious" if prediction == 1 else "Normal"
    confidence = round(abs(suspicious_probability - 0.5) * 200)
    reasons = build_reasons(feature_impacts)
    recommendations = build_recommendations(normalized_input, prediction)

    return {
        "prediction": prediction,
        "message": message,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "confidence": confidence,
        "probability": round(suspicious_probability, 4),
        "summary": build_summary(message, risk_level, feature_impacts),
        "input_snapshot": {
            FEATURE_METADATA[column]["label"]: format_feature_value(column, normalized_input[column])
            for column in FEATURE_COLUMNS
        },
        "reasons": reasons,
        "recommendations": recommendations,
        "explanation": {
            "base_value": float(base_value),
            "feature_impacts": feature_impacts,
        },
    }


def explain_prediction(input_data):
    return analyze_security_event(input_data)["explanation"]

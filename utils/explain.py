from pathlib import Path

import joblib
import pandas as pd
import shap


PROJECT_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_DIR / "model" / "model.pkl"
FEATURE_COLUMNS = ["login_time", "failed_attempts", "ip_risk", "location_change"]

model = joblib.load(MODEL_PATH)
explainer = shap.TreeExplainer(model)


def explain_prediction(input_data):
    df = pd.DataFrame([[input_data[column] for column in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
    shap_result = explainer(df)
    values = shap_result.values[0]
    base_value = shap_result.base_values[0]

    if hasattr(values, "ndim") and values.ndim > 1:
        values = values[:, 1]

    if hasattr(base_value, "__len__") and not isinstance(base_value, str):
        base_value = base_value[1]

    return {
        "base_value": float(base_value),
        "feature_impacts": [
            {
                "feature": column,
                "value": float(df.iloc[0][column]),
                "impact": float(impact),
            }
            for column, impact in zip(FEATURE_COLUMNS, values)
        ],
    }

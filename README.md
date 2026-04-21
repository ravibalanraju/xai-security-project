# Explainable AI-Based Security Alert System

An interactive prototype that detects suspicious login activity and explains why the model raised an alert.

## Overview

This project simulates security login events, scores them with a Random Forest classifier, and translates SHAP output into analyst-friendly reasons. It includes both a Flask API and a dashboard-style web interface so you can test scenarios without using Postman every time.

## What Makes It Useful

- Detects suspicious vs normal login activity
- Generates a risk score from 0 to 100
- Explains which features raised or lowered the alert
- Produces human-readable analyst reasons
- Suggests next-step investigation actions
- Includes an interactive dashboard with preset scenarios

## Project Structure

```text
xai-security-project/
├── app/
│   ├── static/
│   │   ├── app.js
│   │   └── style.css
│   ├── templates/
│   │   └── index.html
│   ├── __init__.py
│   └── app.py
├── data/
│   └── dataset.csv
├── model/
│   ├── __init__.py
│   ├── model.pkl
│   └── train_model.py
├── utils/
│   ├── __init__.py
│   └── explain.py
├── .gitignore
├── main.py
└── requirements.txt
```

## Tech Stack

- Python
- Flask
- pandas
- scikit-learn
- SHAP
- NumPy

## How It Works

1. Simulated login data is stored in `data/dataset.csv`.
2. `model/train_model.py` trains a Random Forest classifier.
3. `utils/explain.py` calculates SHAP feature contributions.
4. `app/app.py` serves predictions and the interactive dashboard.
5. `app/static/app.js` updates the UI with risk scores, reasons, and recent analyses.

## Input Features

| Feature | Meaning |
| --- | --- |
| `login_time` | Hour of login from `0` to `23` |
| `failed_attempts` | Failed login attempts before the event |
| `ip_risk` | `1` means the source IP is unknown or risky |
| `location_change` | `1` means the login came from an unusual location |
| `label` | `1` is suspicious, `0` is normal |

## Quick Start

Install dependencies:

```bash
pip install -r requirements.txt
```

Train the model:

```bash
python main.py train
```

Start the application:

```bash
python main.py serve
```

Then open:

```text
http://127.0.0.1:5000
```

## Dashboard Features

The web interface now includes:

- Scenario presets for quick testing
- Interactive input controls
- Live risk score visualization
- Human-readable alert summaries
- SHAP-based feature impact breakdown
- Recommended analyst actions
- Recent analysis history

## API Usage

### POST `/predict`

Example request:

```bash
curl -X POST http://127.0.0.1:5000/predict \
  -H "Content-Type: application/json" \
  -d "{\"login_time\":2,\"failed_attempts\":5,\"ip_risk\":1,\"location_change\":1}"
```

Example response:

```json
{
  "prediction": 1,
  "message": "Suspicious",
  "risk_score": 91,
  "risk_level": "Critical",
  "summary": "Critical risk alert triggered mainly by failed attempts and ip reputation.",
  "reasons": [
    "There were 5 failed attempts before the successful event. This raised the alert score."
  ]
}
```

### GET `/health`

Use this endpoint to verify that the service and trained model are available.

## Example Workflow

1. Open the dashboard.
2. Load a preset such as `After-Hours Brute Force`.
3. Click `Analyze Activity`.
4. Review the risk score, explanation, and recommended actions.
5. Adjust the inputs to observe how the explanation changes.

## Future Enhancements

- Add authentication and user roles
- Store alerts in a database
- Track analyst feedback for retraining
- Add more realistic enterprise log features
- Visualize trends over time with charts

## License

This project is intended as a learning and demonstration prototype.

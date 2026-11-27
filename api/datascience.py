"""British Airways Data Science findings, served as static data.

Task: predict whether a customer completes a flight booking. The model is
a RandomForest trained on 49,281 cleaned rows (50,000 raw) with 532
features. Figures are the exact test-set results from the simulation's
own analysis (80/20 split, seed 42) — see task2-metrics.json in the
forage-ba working copy. Nothing here is a live model: the numbers are
reported, and the recommendation is the honest one from that analysis.
"""
BA_MODEL = {
    "task": "Predict whether a customer completes a flight booking",
    "model": "RandomForest",
    "dataset": {
        "rows_raw": 50000,
        "rows_clean": 49281,
        "features": 532,
        "train_rows": 39424,
        "test_rows": 9857,
        "positive_rate_pct": 15.0,
    },
    "metrics": {
        "accuracy_pct": 85.1,
        "precision_pct": 58.3,
        "recall_pct": 1.4,
        "f1": 0.03,
        "roc_auc": 0.78,
    },
    "top_features": [
        "purchase_lead",
        "booking_origin_Malaysia",
        "length_of_stay",
        "flight_hour",
        "booking_origin_Australia",
    ],
    "recommendation": "Do not deploy as-is",
    "recommendation_reason": (
        "Recall is only 1.4% — the model misses almost all actual bookings, "
        "so despite 85.1% accuracy it cannot be trusted to predict booking "
        "completion. High accuracy here mostly reflects the 85% of customers "
        "who never book."
    ),
    "source": "British Airways Data Science job simulation (Forage), November 2026",
}

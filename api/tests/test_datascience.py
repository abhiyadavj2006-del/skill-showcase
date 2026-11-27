"""Tests for the data-science findings endpoint (GET /api/datascience).

Figures are the exact test-set results from the British Airways Data
Science simulation's own analysis (see api/datascience.py).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app  # noqa: E402


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_datascience_metrics(client):
    r = client.get("/api/datascience")
    assert r.status_code == 200
    body = r.get_json()
    assert body["task"] == "Predict whether a customer completes a flight booking"
    assert body["model"] == "RandomForest"
    metrics = body["metrics"]
    assert metrics["accuracy_pct"] == 85.1
    assert metrics["precision_pct"] == 58.3
    assert metrics["recall_pct"] == 1.4
    assert metrics["f1"] == 0.03
    assert metrics["roc_auc"] == 0.78
    assert body["dataset"]["rows_clean"] == 49281
    assert body["dataset"]["features"] == 532
    assert body["recommendation"] == "Do not deploy as-is"
    assert "1.4%" in body["recommendation_reason"]
    assert "purchase_lead" in body["top_features"]


def test_datascience_post_not_allowed(client):
    r = client.post("/api/datascience", json={})
    assert r.status_code == 405
    assert r.get_json()["error"] == "Method not allowed"

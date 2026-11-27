"""Tests for the phishing-risk analyser (POST /api/phishing/analyse).

Run from the repo root:  python -m pytest api/tests -v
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


OBVIOUS_PHISH = {
    "sender": "Mastercard IT Service Desk <support@mastercard-secure-login.com>",
    "subject": "URGENT: Your account will be suspended - verify now",
    "body": ("Dear Customer, your account will be closed unless you act now. "
             "Click the link below to verify and enter your password."),
    "links": ["https://bit.ly/verify-now"],
    "attachments": ["invoice.exe"],
}

LEGIT_MAIL = {
    "sender": "Abhi Yadav <abhiyadavj2006@gmail.com>",
    "subject": "Hackathon Rivals - weekly update",
    "body": ("Hi team, here are this week's updates from the hackathon "
             "platform. No action needed - see you at the next meetup."),
    "links": [],
    "attachments": [],
}

BORDERLINE_MAIL = {
    "sender": "Support <support@company-helpdesk.com>",
    "subject": "Please verify your account",
    "body": ("Dear Customer, please verify your account and confirm your "
             "password to keep using the service."),
    "links": ["https://company-helpdesk.com/login"],
    "attachments": [],
}


def test_obvious_phish_scores_high(client):
    r = client.post("/api/phishing/analyse", json=OBVIOUS_PHISH)
    assert r.status_code == 200
    body = r.get_json()
    assert body["level"] == "High"
    assert body["score"] >= 60
    assert len(body["reasons"]) >= 4
    assert any("Mastercard" in reason or "mastercard" in reason
               for reason in body["reasons"])
    assert any("STOP" in tip for tip in body["advice"])
    assert any("CHECK" in tip for tip in body["advice"])
    assert any("REPORT" in tip for tip in body["advice"])


def test_legitimate_mail_scores_low(client):
    r = client.post("/api/phishing/analyse", json=LEGIT_MAIL)
    assert r.status_code == 200
    body = r.get_json()
    assert body["level"] == "Low"
    assert body["score"] < 30
    assert body["reasons"] == []


def test_borderline_mail_scores_medium(client):
    r = client.post("/api/phishing/analyse", json=BORDERLINE_MAIL)
    assert r.status_code == 200
    body = r.get_json()
    assert body["level"] == "Medium"
    assert 30 <= body["score"] < 60


def test_links_and_attachments_flagged(client):
    r = client.post("/api/phishing/analyse", json={
        "sender": "Someone <someone@example.com>",
        "subject": "Photos from the trip",
        "body": "Here are the photos, see the attached file.",
        "links": ["http://93.184.216.34/login"],
        "attachments": ["photos.zip", "setup.bat"],
    })
    assert r.status_code == 200
    body = r.get_json()
    assert body["level"] == "High"
    assert any("IP address" in reason for reason in body["reasons"])
    assert any("setup.bat" in reason for reason in body["reasons"])


def test_missing_fields_400(client):
    assert client.post("/api/phishing/analyse", json={}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={"subject": "x", "body": "y"}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={"sender": "x", "body": "y"}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={"sender": "x", "subject": "y"}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={"sender": "  ", "subject": "y",
                             "body": "z"}).status_code == 400


def test_bad_input_400(client):
    base = {"sender": "a@b.com", "subject": "hi", "body": "hello"}
    assert client.post("/api/phishing/analyse",
                       data="hello", content_type="text/plain").status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={**base, "links": "not-a-list"}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={**base, "links": [42]}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={**base, "attachments": "x.exe"}).status_code == 400
    assert client.post("/api/phishing/analyse",
                       json={**base, "subject": "x" * 501}).status_code == 400


def test_phishing_get_not_allowed(client):
    r = client.get("/api/phishing/analyse")
    assert r.status_code == 405
    assert r.get_json()["error"] == "Method not allowed"

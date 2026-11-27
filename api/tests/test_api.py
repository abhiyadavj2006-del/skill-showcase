"""Tests for the skill-showcase API.

Run from the repo root:  python -m pytest api/tests -v
(uses the venv: ~/workspace/skill-showcase-venv or .venv with Flask+pytest)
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


# --- index / health ------------------------------------------------------
def test_index_lists_endpoints(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.get_json()
    assert body["service"] == "skill-showcase-api"
    assert "GET /api/downtime" in body["endpoints"]
    assert "GET /api/financials" in body["endpoints"]
    assert "POST /api/chat" in body["endpoints"]


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok", "service": "skill-showcase-api"}


def test_unknown_route_is_json_404(client):
    r = client.get("/nope")
    assert r.status_code == 404
    assert r.get_json()["error"] == "Not found"


# --- downtime ------------------------------------------------------------
def test_downtime_totals(client):
    r = client.get("/api/downtime")
    assert r.status_code == 200
    data = r.get_json()
    assert data["total_minutes"] == 1030
    assert data["unhealthy_pings"] == 103
    factories = {f["factory"]: f["minutes"] for f in data["by_factory"]}
    assert factories == {"Seiko": 480, "Shenzhen": 420, "Meiyo": 110, "Berlin": 20}
    devices = {d["device"]: d["minutes"] for d in data["by_device"]}
    assert devices["LaserWelder"] == 480
    assert devices["LaserCutter"] == 430
    assert devices["HeavyDutyDrill"] == 70
    assert devices["Furnace"] == 20
    assert devices["CNC"] == 10
    assert devices["SpotWelder"] == 10
    assert devices["ConveyorBelt"] == 10
    assert devices["AirWrench"] == 0
    assert devices["MetalPress"] == 0
    assert sum(factories.values()) == 1030
    assert any("Seiko" in f and "100%" in f for f in data["findings"])


def test_downtime_factory_filter(client):
    r = client.get("/api/downtime?factory=Seiko")
    assert r.status_code == 200
    data = r.get_json()
    assert data["by_factory"] == [
        {"factory": "Seiko", "location": "Osaka", "minutes": 480}]
    assert data["total_minutes"] == 480


def test_downtime_factory_filter_case_insensitive(client):
    r = client.get("/api/downtime?factory=seiko")
    assert r.status_code == 200
    assert r.get_json()["total_minutes"] == 480


def test_downtime_device_filter(client):
    r = client.get("/api/downtime?device=LaserCutter")
    assert r.status_code == 200
    data = r.get_json()
    assert data["by_device"] == [{"device": "LaserCutter", "minutes": 430}]
    assert data["total_minutes"] == 430


def test_downtime_unknown_factory_400(client):
    r = client.get("/api/downtime?factory=Bogus")
    assert r.status_code == 400
    assert r.get_json()["error"] == "Bad request"


def test_downtime_unknown_device_400(client):
    r = client.get("/api/downtime?device=Bogus")
    assert r.status_code == 400


def test_downtime_both_filters_400(client):
    r = client.get("/api/downtime?factory=Seiko&device=LaserWelder")
    assert r.status_code == 400


# --- financials ----------------------------------------------------------
def test_financials_all_companies(client):
    r = client.get("/api/financials")
    assert r.status_code == 200
    data = r.get_json()
    assert set(data["companies"]) == {"Microsoft", "Tesla", "Apple"}
    msft25 = data["companies"]["Microsoft"]["years"]["2025"]
    assert msft25["revenue"] == 281724
    assert msft25["net_income"] == 101832
    assert msft25["net_margin_pct"] == 36.15
    assert msft25["revenue_growth_pct"] == 14.93
    assert msft25["equity"] == 343479
    assert msft25["roa_pct"] == 16.45


def test_financials_tesla_decline(client):
    r = client.get("/api/financials?company=Tesla")
    assert r.status_code == 200
    tesla = r.get_json()["companies"]["Tesla"]
    assert set(r.get_json()["companies"]) == {"Tesla"}
    assert tesla["years"]["2024"]["net_income_growth_pct"] == -52.23
    assert tesla["years"]["2025"]["net_income_growth_pct"] == -46.11
    assert tesla["years"]["2025"]["net_margin_pct"] == 4.07


def test_financials_apple_2025(client):
    r = client.get("/api/financials?company=Apple&year=2025")
    assert r.status_code == 200
    apple = r.get_json()["companies"]["Apple"]
    assert list(apple["years"]) == ["2025"]
    assert apple["years"]["2025"]["equity"] == 73733
    assert apple["years"]["2025"]["roa_pct"] == 31.18
    assert apple["years"]["2025"]["net_margin_pct"] == 26.92


def test_financials_year_filter(client):
    r = client.get("/api/financials?year=2023")
    assert r.status_code == 200
    for company in r.get_json()["companies"].values():
        assert list(company["years"]) == ["2023"]
        # 2023 has no previous year, so no growth fields
        assert "revenue_growth_pct" not in company["years"]["2023"]


def test_financials_unknown_company_400(client):
    r = client.get("/api/financials?company=FakeCorp")
    assert r.status_code == 400
    assert "Unknown company" in r.get_json()["detail"]


def test_financials_bad_year_400(client):
    assert client.get("/api/financials?year=2020").status_code == 400
    assert client.get("/api/financials?year=abc").status_code == 400


# --- chat ------------------------------------------------------------------
def test_chat_revenue(client):
    r = client.post("/api/chat", json={"message": "What is Microsoft's total revenue in 2025?"})
    assert r.status_code == 200
    body = r.get_json()
    assert body["understood"] is True
    assert "$281,724 million" in body["reply"]


def test_chat_net_income_change(client):
    r = client.post("/api/chat", json={"message": "How has Tesla's net income changed over the last year?"})
    assert r.status_code == 200
    reply = r.get_json()["reply"]
    assert "decreased" in reply
    assert "-46.1%" in reply


def test_chat_highest_revenue(client):
    r = client.post("/api/chat", json={"message": "Which company had the highest revenue in 2025?"})
    assert r.status_code == 200
    reply = r.get_json()["reply"]
    assert reply.startswith("Apple had the highest total revenue in 2025")


def test_chat_margin(client):
    r = client.post("/api/chat", json={"message": "What is Apple's net margin in 2025?"})
    assert r.status_code == 200
    assert "26.92%" in r.get_json()["reply"]


def test_chat_unknown_message(client):
    r = client.post("/api/chat", json={"message": "What is the weather today?"})
    assert r.status_code == 200
    body = r.get_json()
    assert body["understood"] is False
    assert body["reply"].startswith("Sorry, I can only provide")


def test_chat_missing_message_400(client):
    assert client.post("/api/chat", json={}).status_code == 400
    assert client.post("/api/chat", json={"message": "   "}).status_code == 400
    assert client.post("/api/chat", json={"message": 42}).status_code == 400


def test_chat_non_json_400(client):
    r = client.post("/api/chat", data="hello", content_type="text/plain")
    assert r.status_code == 400


def test_chat_too_long_400(client):
    r = client.post("/api/chat", json={"message": "x" * 501})
    assert r.status_code == 400


def test_chat_get_not_allowed(client):
    r = client.get("/api/chat")
    assert r.status_code == 405
    assert r.get_json()["error"] == "Method not allowed"

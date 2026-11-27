"""skill-showcase API — Flask REST API (Python stdlib + Flask only).

Endpoints:
    GET  /                service index
    GET  /health          liveness check
    GET  /api/downtime    Daikibo telemetry downtime aggregates
    GET  /api/financials  SEC EDGAR 10-K figures + derived ratios
    POST /api/chat        rule-based financial chatbot

All data is static, computed from Abhi Yadav's own simulation work (see
data.py). No database, no external calls, no secrets. Every endpoint
validates its input and answers errors as JSON.

Run locally:
    pip install -r requirements.txt
    python app.py            # listens on http://localhost:5000
"""
import os

from flask import Flask, abort, jsonify, request

from chatbot import UNKNOWN_REPLY, answer as chatbot_answer
from data import DOWNTIME, FINANCIALS, FINANCIALS_SOURCE, derived_metrics
from datascience import BA_MODEL
from security import analyse_email

app = Flask(__name__)

MAX_CHAT_MESSAGE_LEN = 500
MAX_PHISHING_SUBJECT_LEN = 500
MAX_PHISHING_BODY_LEN = 20000
MAX_PHISHING_LINKS = 50
MAX_PHISHING_ATTACHMENTS = 20
YEARS = (2023, 2024, 2025)


# --- error handling (always JSON) ----------------------------------------
@app.errorhandler(400)
def bad_request(err):
    return jsonify({"error": "Bad request",
                    "detail": getattr(err, "description", "Bad request")}), 400


@app.errorhandler(404)
def not_found(err):
    return jsonify({"error": "Not found",
                    "detail": "No such route: {}".format(request.path)}), 404


@app.errorhandler(405)
def method_not_allowed(err):
    return jsonify({"error": "Method not allowed",
                    "detail": "This route does not support {}".format(request.method)}), 405


@app.after_request
def add_cors_headers(response):
    # Public, read-only data API: allow any origin (no credentials involved).
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


# --- helpers ---------------------------------------------------------------
def _financials_payload(companies=None, year=None):
    """Build the financials payload, optionally narrowed by company/year."""
    out = {}
    for name, info in FINANCIALS.items():
        if companies is not None and name not in companies:
            continue
        years = {}
        for y in sorted(info["years"]):
            if year is not None and y != year:
                continue
            row = dict(info["years"][y])
            prev = info["years"].get(y - 1)
            row.update(derived_metrics(row, prev))
            years[str(y)] = row
        out[name] = {
            "fiscal_year_end": info["fiscal_year_end"],
            "unit": info["unit"],
            "years": years,
        }
    return {
        "unit": "USD millions",
        "source": FINANCIALS_SOURCE,
        "companies": out,
    }


# --- routes ----------------------------------------------------------------
@app.get("/")
def index():
    return jsonify({
        "service": "skill-showcase-api",
        "author": "Abhi Yadav",
        "endpoints": {
            "GET /health": "liveness check",
            "GET /api/downtime": "Daikibo telemetry downtime aggregates",
            "GET /api/financials": "10-K figures + derived ratios (?company=&year=)",
            "GET /api/datascience": "British Airways booking model: metrics + recommendation",
            "POST /api/phishing/analyse": "rule-based phishing-risk analyser {\"sender\", \"subject\", \"body\", \"links\"?, \"attachments\"?}",
            "POST /api/chat": "rule-based financial chatbot {\"message\": str}",
        },
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "skill-showcase-api"})


@app.get("/api/downtime")
def downtime():
    factory = request.args.get("factory")
    device = request.args.get("device")
    if factory is not None and device is not None:
        abort(400, description="Provide at most one of ?factory= or ?device=.")
    payload = {
        "source": DOWNTIME["source"],
        "method": DOWNTIME["method"],
        "total_minutes": DOWNTIME["total_minutes"],
        "unhealthy_pings": DOWNTIME["unhealthy_pings"],
        "by_factory": DOWNTIME["by_factory"],
        "by_device": DOWNTIME["by_device"],
        "findings": DOWNTIME["findings"],
    }
    if factory is not None:
        match = [f for f in DOWNTIME["by_factory"]
                 if f["factory"].lower() == factory.lower()]
        if not match:
            abort(400, description="Unknown factory: {!r}.".format(factory))
        payload["by_factory"] = match
        payload["total_minutes"] = match[0]["minutes"]
    if device is not None:
        match = [d for d in DOWNTIME["by_device"]
                 if d["device"].lower() == device.lower()]
        if not match:
            abort(400, description="Unknown device: {!r}.".format(device))
        payload["by_device"] = match
        payload["total_minutes"] = match[0]["minutes"]
    return jsonify(payload)


@app.get("/api/financials")
def financials():
    company = request.args.get("company")
    year_raw = request.args.get("year")
    year = None
    if company is not None and company not in FINANCIALS:
        abort(400, description="Unknown company: {!r}. "
              "Use one of: {}.".format(company, ", ".join(sorted(FINANCIALS))))
    if year_raw is not None:
        try:
            year = int(year_raw)
        except ValueError:
            abort(400, description="year must be an integer, got {!r}.".format(year_raw))
        if year not in YEARS:
            abort(400, description="year must be one of 2023, 2024, 2025, got {}.".format(year))
    companies = {company} if company is not None else None
    return jsonify(_financials_payload(companies=companies, year=year))


@app.get("/api/datascience")
def datascience():
    return jsonify(BA_MODEL)


@app.post("/api/phishing/analyse")
def phishing_analyse():
    if not request.is_json:
        abort(400, description="Send a JSON body: "
              "{\"sender\": \"...\", \"subject\": \"...\", \"body\": \"...\"}.")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, description="Body must be a JSON object.")
    sender = body.get("sender")
    subject = body.get("subject")
    text = body.get("body")
    links = body.get("links", [])
    attachments = body.get("attachments", [])
    if not isinstance(sender, str) or not sender.strip():
        abort(400, description="\"sender\" must be a non-empty string.")
    if not isinstance(subject, str) or not subject.strip():
        abort(400, description="\"subject\" must be a non-empty string.")
    if not isinstance(text, str) or not text.strip():
        abort(400, description="\"body\" must be a non-empty string.")
    if len(subject) > MAX_PHISHING_SUBJECT_LEN:
        abort(400, description="\"subject\" must be at most {} characters."
              .format(MAX_PHISHING_SUBJECT_LEN))
    if len(text) > MAX_PHISHING_BODY_LEN:
        abort(400, description="\"body\" must be at most {} characters."
              .format(MAX_PHISHING_BODY_LEN))
    if not isinstance(links, list) \
            or not all(isinstance(link, str) for link in links):
        abort(400, description="\"links\" must be a list of strings.")
    if len(links) > MAX_PHISHING_LINKS:
        abort(400, description="\"links\" must have at most {} entries."
              .format(MAX_PHISHING_LINKS))
    if not isinstance(attachments, list) \
            or not all(isinstance(name, str) for name in attachments):
        abort(400, description="\"attachments\" must be a list of strings.")
    if len(attachments) > MAX_PHISHING_ATTACHMENTS:
        abort(400, description="\"attachments\" must have at most {} entries."
              .format(MAX_PHISHING_ATTACHMENTS))
    return jsonify(analyse_email({
        "sender": sender,
        "subject": subject,
        "body": text,
        "links": links,
        "attachments": attachments,
    }))


@app.post("/api/chat")
def chat():
    if not request.is_json:
        abort(400, description="Send a JSON body: {\"message\": \"...\"}.")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, description="Body must be a JSON object.")
    message = body.get("message")
    if not isinstance(message, str) or not message.strip():
        abort(400, description="\"message\" must be a non-empty string.")
    if len(message) > MAX_CHAT_MESSAGE_LEN:
        abort(400, description="\"message\" must be at most {} characters.".format(MAX_CHAT_MESSAGE_LEN))
    reply = chatbot_answer(message)
    return jsonify({"reply": reply, "understood": reply != UNKNOWN_REPLY})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)

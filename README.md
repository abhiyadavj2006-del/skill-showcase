# Skill Showcase

A working portfolio project by **Abhi Yadav** (BTech CSE, 2nd year, Goel Institute of
Technology and Management, Lucknow) that proves the skills behind his certificates with
real, running code and real data — not screenshots.

- **`api/`** — a Flask REST API (Python stdlib + Flask only) serving downtime analytics,
  10-K financials with derived ratios, a rule-based financial chatbot, a rule-based
  phishing-risk analyser and British Airways model findings. Fully covered by a pytest
  suite.
- **`web/`** — a React + Vite dashboard with five views (Downtime, Financials, Chatbot,
  Phishing Check, Data Science) that calls the API.
- **`Dockerfile` + `docker-compose.yml`** — run the whole showcase (API + dashboard) with
  one command; see [Deploying](#deploying).

## Run it locally

### API

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python app.py            # http://localhost:5000 (set PORT to change)
```

Run the tests:

```bash
python -m pytest tests -v
```

### Frontend

```bash
cd web
npm install
cp .env.example .env     # edit VITE_API_URL if your API is not on localhost:5000
npm run dev              # http://localhost:5173
npm run build            # production build into web/dist
```

The API base URL comes from `VITE_API_URL` (see `web/.env.example`). It defaults to
`http://localhost:5000` and is never hardcoded to a deployment.

### Docker (API + dashboard together)

```bash
docker compose up     # API on http://localhost:5000, dashboard on http://localhost:5173
```

Or build and run just the API:

```bash
docker build -t skill-showcase-api .
docker run -p 5000:5000 skill-showcase-api
```

### Deploying

- API: `gunicorn app:app` from `api/` (or any WSGI host), or the `Dockerfile` above.
  No environment variables or secrets are required.
- Web: `npm run build`, then serve `web/dist` from any static host.
- Docker Compose: `docker compose up` runs both services (see above).

Free-hosting notes (docs only — the project is not deployed to any of these yet):
the API container fits any host that runs a Docker image or a Python WSGI app
(Railway, Render and similar free tiers), and `web/dist` fits any static host
(Vercel, Netlify, GitHub Pages). The dashboard needs only `VITE_API_URL` set to
the deployed API address.

## API contract

| Method | Route | Description |
| ------ | ----- | ----------- |
| GET | `/` | Service index |
| GET | `/health` | `{"status": "ok", "service": "skill-showcase-api"}` |
| GET | `/api/downtime` | Daikibo telemetry downtime aggregates. Optional `?factory=<name>` or `?device=<type>` (one at a time) |
| GET | `/api/financials` | 10-K figures + derived ratios. Optional `?company=<name>` and `?year=<2023\|2024\|2025>` |
| GET | `/api/datascience` | British Airways booking model: metrics, top features, do-not-deploy recommendation |
| POST | `/api/phishing/analyse` | Phishing-risk score 0–100 with level and reasons. Body: `{"sender", "subject", "body", "links"?, "attachments"?}` |
| POST | `/api/chat` | `{"message": "..."}` → `{"reply": "...", "understood": true/false}` |

All errors are JSON: `{"error": "...", "detail": "..."}`. Bad input returns 400
(unknown company/factory/device, bad year, missing or over-long chat message, non-JSON
body). Unknown routes return 404, wrong methods 405.

### Example

```bash
curl http://localhost:5000/api/downtime?factory=Seiko
curl "http://localhost:5000/api/financials?company=Apple&year=2025"
curl http://localhost:5000/api/datascience
curl -X POST http://localhost:5000/api/phishing/analyse \
  -H 'Content-Type: application/json' \
  -d '{"sender": "Mastercard IT Service Desk <support@mastercard-secure-login.com>", "subject": "URGENT: verify now", "body": "Dear Customer, verify and enter your password.", "links": ["https://bit.ly/verify-now"], "attachments": ["invoice.exe"]}'
curl -X POST http://localhost:5000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message": "What is Microsoft total revenue in 2025?"}'
```

## Where the data comes from

- **Downtime** — computed aggregates from the Daikibo telemetry dataset (May 2021,
  160,704 records, 4 factories × 9 device types), analysed in the Deloitte Data
  Analytics job simulation. Method: Unhealthy = 10 minutes per "unhealthy" status
  ping; 103 unhealthy pings → 1,030 minutes total. The 61 MB raw file is **not**
  shipped; only the computed figures live in `api/data.py`.
- **Financials** — figures from SEC EDGAR 10-K filings for Microsoft, Tesla and
  Apple, 2023–2025, extracted in the BCG GenAI simulation (Task 1). Ratios (YoY
  growth, net margin, equity, ROA, liabilities/equity) are computed in code.
- **Chatbot** — a rule-based prototype (keyword matching, stdlib only). It answers
  predefined questions about revenue, net income, margins, growth and comparisons
  for the three companies. No ML, no live data.
- **Phishing analysis** — a rule-based scorer (no ML, no external lookups). The
  signals are the ones taught in the Mastercard Cybersecurity simulation's training
  deck: fake urgency, sender display-name vs domain mismatch, URL shorteners,
  IP-address hosts, lookalike domains, plain-http login links, generic greeting
  combined with a credential request, and executable/script attachments. The advice
  returned with every analysis is the deck's Stop–Check–Report routine.
- **Data science** — the exact test-set results of the RandomForest model from the
  British Airways Data Science simulation (accuracy 85.1%, precision 58.3%, recall
  1.4%, F1 0.03, ROC-AUC 0.78; 49,281 cleaned rows, 532 features). These are reported
  figures, not a live model, and the honest recommendation from that analysis is
  kept: **do not deploy as-is** (recall 1.4% means it misses almost all bookings).

## What each module proves

| Module | Skill it demonstrates | Backed by |
| ------ | --------------------- | --------- |
| `api/` downtime endpoint | Python data analysis, REST API design | Deloitte Data Analytics (in progress — Task 1 dashboard completed 27 Nov 2026) |
| `api/` financials endpoint | Data extraction from 10-K filings, ratio analysis | BCG GenAI (complete 27 Nov 2026); BCG Data Science (in progress) |
| `api/` chatbot | Rule-based chatbot, Python | BCG GenAI Task 2 (complete 27 Nov 2026) |
| `api/` phishing analyser | Cybersecurity: phishing detection, input validation | Mastercard Cybersecurity (complete 27 Nov 2026); Deloitte Australia Cyber; Cisco Introduction to Cybersecurity |
| `api/` data-science endpoint | ML model evaluation, honest reporting of metrics | British Airways Data Science (complete 19 Nov 2026) |
| `web/` dashboard | React + Vite, API integration, data visualisation | Y Combinator SWE (complete 27 Nov 2026); Datacom Software Development (complete 27 Nov 2026); CBA Software Engineering; CBA Introduction to Software Engineering; Tata Data Visualisation |
| `api/tests/` + CI | pytest, GitHub Actions | HPE SWE; Walmart SWE; Datacom Software Development |
| `Dockerfile` + `docker-compose.yml` | Containerisation, cloud deployment | Google Cloud ACE learning path (complete 13 Nov 2026); GFG × Google Cloud badges; AWS Cloud Practitioner Essentials |
| Flask API structure | Flask + REST | DSA Problems API (own earlier project, live on Vercel) |
| This repo itself (version control, Actions, README) | Git, GitHub, CI/CD | GitHub Skills Introduction to GitHub |

## Every certificate, and what proves it

| Certificate | Status | Proved by in this repo |
| ----------- | ------ | ---------------------- |
| Walmart Advanced Software Engineering (Forage) | Complete 15 Nov 2026 | `api/` structure, tests + CI (engineering practices) |
| HPE Software Engineering (Forage) | Complete 16 Nov 2026 | `api/tests/` + CI |
| TATA GenAI (Forage) | Complete 16 Nov 2026 | `api/` financials + chatbot (GenAI data work) |
| Tata Data Visualisation (Forage) | Complete 16 Nov 2026 | `web/` dashboard charts and tables |
| Deloitte Australia Cyber (Forage) | Complete 15 Nov 2026 | `api/` phishing analyser |
| Deloitte Technology (Forage) | Complete 13 Dec 2025 | `api/` design, tests + CI (technology practices) |
| Commonwealth Bank Software Engineering (Forage) | Complete 19 Nov 2026 | `web/` dashboard + `api/` endpoints |
| British Airways Data Science (Forage) | Complete 19 Nov 2026 | `api/` data-science endpoint (exact model metrics) |
| Commonwealth Bank Introduction to Software Engineering (Forage) | Complete 19 Nov 2026 | `web/` dashboard (frontend fundamentals) |
| Datacom Software Development (Forage) | Complete 27 Nov 2026 | `web/` dashboard + `api/` (debugging and code quality) |
| Mastercard Cybersecurity (Forage) | Complete 27 Nov 2026 | `api/` phishing analyser (Stop–Check–Report) |
| BCG GenAI (Forage) | Complete 27 Nov 2026 | `api/` financials + chatbot |
| Y Combinator Working as a Software Engineer at a Start Up (Forage) | Complete 27 Nov 2026 | `web/` dashboard (React) + `api/` REST design |
| BCG Data Science (Forage) | In progress | `api/` financials (data extraction and analysis) — not claimed complete |
| Deloitte Data Analytics (Forage) | In progress | `api/` downtime endpoint (Task 1 dashboard) — not claimed complete |
| Google Cloud ACE learning path (Google Skills) | Complete 13 Nov 2026 | `Dockerfile` + `docker-compose.yml` + Deploy section (cloud deployment) |
| GeeksforGeeks × Google Cloud badges (5) | Complete 12 Nov 2026 | `Dockerfile` + `docker-compose.yml` (cloud skills) |
| Cisco Introduction to Cybersecurity | Complete 2026 | `api/` phishing analyser |
| Cisco Python Essentials 1 | Complete 2026 | `api/` Python code + pytest suite |
| IBM SkillsBuild AI Fundamentals | Complete 20 Nov 2026 | `api/` chatbot (rule-based AI) + data-science endpoint (ML metrics) |
| AWS Cloud Practitioner Essentials | Complete 20 Nov 2026 | `Dockerfile` + `docker-compose.yml` (cloud concepts) |
| Google Introduction to Generative AI | Complete 2026 | `api/` chatbot + financials (GenAI data work) |
| GitHub Skills Introduction to GitHub | Complete 2026 | This repo itself: version control, GitHub Actions CI |

No certificate is listed without something in the repo that backs it.

## Honest notes — what this repo does NOT claim

- **No Django.** The stack here is Flask, React, Node/Express-style JavaScript and
  Python. Django has not been used.
- **No certification exam passed.** The Google Cloud ACE *learning path* is complete;
  the ACE exam itself ($125, needs a card) was **not** taken. The Oracle OCI
  Foundations learning path is complete; its exam was **not** taken. Nothing here
  claims a passed exam.
- **Not live Tableau output.** The downtime figures were computed with Python
  (pandas/matplotlib) from the real telemetry data; the dashboard chart in the
  simulation was built the same way, not in Tableau.
- **The chatbot is rule-based**, not an ML model — it matches keywords against the
  2023–2025 figures above.
- **The phishing analyser is rule-based too** — string and URL checks only, no ML and
  no external lookups. Its scores are a demonstration, not a security product.
- **The British Airways model is not deployed.** Its metrics are reported exactly as
  measured, and the recommendation stands: do not deploy as-is, because 1.4% recall
  misses almost all actual bookings.
- **Two simulations are still in progress and are not claimed complete:** BCG Data
  Science and Deloitte Data Analytics. Only the parts actually finished (BCG GenAI
  financials, the Deloitte downtime dashboard) are in this repo.
- **No secrets.** The repo contains no API keys, passwords, tokens or credentials
  of any kind. The API serves only public, static, computed data.

## Continuous integration

`.github/workflows/ci.yml` runs the pytest suite and the Vite production build on
every push and pull request. The workflow file lives in this repo's
`.github/workflows/` folder. (It was first added through the GitHub web UI because
the CLI token used for the first push lacked the `workflow` scope — future
workflow-file changes need the web UI too.)

## License

MIT — see [LICENSE](LICENSE).

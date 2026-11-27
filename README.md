# Skill Showcase

A working portfolio project by **Abhi Yadav** (BTech CSE, 2nd year, Goel Institute of
Technology and Management, Lucknow) that proves the skills behind his certificates with
real, running code and real data — not screenshots.

- **`api/`** — a Flask REST API (Python stdlib + Flask only) serving downtime analytics,
  10-K financials with derived ratios, and a rule-based financial chatbot. Fully covered
  by a pytest suite.
- **`web/`** — a React + Vite dashboard with three views (Downtime, Financials, Chatbot)
  that calls the API.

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

### Deploying

- API: `gunicorn app:app` from `api/` (or any WSGI host). No environment variables
  or secrets are required.
- Web: `npm run build`, then serve `web/dist` from any static host.

## API contract

| Method | Route | Description |
| ------ | ----- | ----------- |
| GET | `/` | Service index |
| GET | `/health` | `{"status": "ok", "service": "skill-showcase-api"}` |
| GET | `/api/downtime` | Daikibo telemetry downtime aggregates. Optional `?factory=<name>` or `?device=<type>` (one at a time) |
| GET | `/api/financials` | 10-K figures + derived ratios. Optional `?company=<name>` and `?year=<2023\|2024\|2025>` |
| POST | `/api/chat` | `{"message": "..."}` → `{"reply": "...", "understood": true/false}` |

All errors are JSON: `{"error": "...", "detail": "..."}`. Bad input returns 400
(unknown company/factory/device, bad year, missing or over-long chat message, non-JSON
body). Unknown routes return 404, wrong methods 405.

### Example

```bash
curl http://localhost:5000/api/downtime?factory=Seiko
curl "http://localhost:5000/api/financials?company=Apple&year=2025"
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

## What each module proves

| Module | Skill it demonstrates | Backed by |
| ------ | --------------------- | --------- |
| `api/` downtime endpoint | Python data analysis, REST API design | Deloitte Data Analytics (in progress — Task 1 dashboard completed 27 Nov 2026) |
| `api/` financials endpoint | Data extraction from 10-K filings, ratio analysis | BCG GenAI (complete 27 Nov 2026); BCG Data Science (in progress) |
| `api/` chatbot | Rule-based chatbot, Python | BCG GenAI Task 2 (complete 27 Nov 2026) |
| `web/` dashboard | React + Vite, API integration, data visualisation | Y Combinator SWE (complete 27 Nov 2026); Datacom Software Development (complete 27 Nov 2026) |
| `api/tests/` + CI | pytest, GitHub Actions | HPE SWE; Walmart SWE; Datacom Software Development |
| Flask API structure | Flask + REST | DSA Problems API (own earlier project, live on Vercel) |

Other completed work in the background: Walmart Advanced SWE, HPE SWE, TATA GenAI,
Tata Data Visualisation, Deloitte Australia Cyber, Deloitte Technology, Commonwealth
Bank Software Engineering, British Airways Data Science, Commonwealth Bank
Introduction to Software Engineering, Mastercard Cybersecurity (all Forage job
simulations, certificates earned Nov 2026); Google Cloud ACE learning path complete
(12 activities, 13 Nov 2026); 5 GeeksforGeeks × Google Cloud badges; Cisco
Introduction to Cybersecurity and Python Essentials 1; IBM SkillsBuild AI
Fundamentals; AWS Cloud Practitioner Essentials; Google Introduction to Generative AI;
GitHub Skills Introduction to GitHub.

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
- **No secrets.** The repo contains no API keys, passwords, tokens or credentials
  of any kind. The API serves only public, static, computed data.

## Continuous integration

`.github/workflows/ci.yml` runs the pytest suite and the Vite production build on
every push and pull request. Note: the workflow file is kept in this repo's
`.github/workflows/` folder — if it is missing after cloning, add it via the GitHub
web UI (Actions → New workflow → paste the file), because the CLI token used for the
first push did not have the `workflow` scope needed to push workflow files.

## License

MIT — see [LICENSE](LICENSE).

"""Static data for the skill-showcase API.

All figures are computed results from Abhi Yadav's own completed work:
- Downtime: Daikibo telemetry analysis (Deloitte Data Analytics simulation).
  The 61 MB raw telemetry file is NOT shipped; only the computed aggregates.
- Financials: SEC EDGAR 10-K figures for Microsoft, Tesla and Apple,
  2023-2025 (BCG GenAI simulation, Task 1). Derived ratios are computed
  in code, not hardcoded.

No live data, no external APIs, no secrets.
"""

DOWNTIME = {
    "source": (
        "Daikibo telemetry data, May 2021 (160,704 records, 4 factories x "
        "9 device types). Computed in the Deloitte Data Analytics job "
        "simulation; the raw file is not shipped here."
    ),
    "method": (
        "Unhealthy = 10 minutes of potential downtime for every "
        "'unhealthy' status ping. 103 unhealthy pings x 10 min = "
        "1,030 minutes total downtime."
    ),
    "total_minutes": 1030,
    "unhealthy_pings": 103,
    "by_factory": [
        {"factory": "Seiko", "location": "Osaka", "minutes": 480},
        {"factory": "Shenzhen", "location": "Shenzhen", "minutes": 420},
        {"factory": "Meiyo", "location": "Tokyo", "minutes": 110},
        {"factory": "Berlin", "location": "Berlin", "minutes": 20},
    ],
    "by_device": [
        {"device": "LaserWelder", "minutes": 480},
        {"device": "LaserCutter", "minutes": 430},
        {"device": "HeavyDutyDrill", "minutes": 70},
        {"device": "Furnace", "minutes": 20},
        {"device": "CNC", "minutes": 10},
        {"device": "SpotWelder", "minutes": 10},
        {"device": "ConveyorBelt", "minutes": 10},
        {"device": "AirWrench", "minutes": 0},
        {"device": "MetalPress", "minutes": 0},
    ],
    "findings": [
        "Highest downtime: Seiko (Osaka) — 480 minutes.",
        "At Seiko, 100% of downtime is the LaserWelder "
        "(480 minutes = 48 unhealthy pings x 10 min).",
        "Highest-downtime device overall: LaserWelder (480 minutes).",
    ],
}

FINANCIALS = {
    "Microsoft": {
        "fiscal_year_end": "30 June",
        "unit": "USD millions",
        "years": {
            2023: {"revenue": 211915, "net_income": 72361,
                   "total_assets": 411976, "total_liabilities": 205753,
                   "operating_cash_flow": 87582},
            2024: {"revenue": 245122, "net_income": 88136,
                   "total_assets": 512163, "total_liabilities": 243686,
                   "operating_cash_flow": 118548},
            2025: {"revenue": 281724, "net_income": 101832,
                   "total_assets": 619003, "total_liabilities": 275524,
                   "operating_cash_flow": 136162},
        },
    },
    "Tesla": {
        "fiscal_year_end": "31 December",
        "unit": "USD millions",
        "years": {
            2023: {"revenue": 96773, "net_income": 14974,
                   "total_assets": 106618, "total_liabilities": 43009,
                   "operating_cash_flow": 13256},
            2024: {"revenue": 97690, "net_income": 7153,
                   "total_assets": 122070, "total_liabilities": 48390,
                   "operating_cash_flow": 14923},
            2025: {"revenue": 94827, "net_income": 3855,
                   "total_assets": 137806, "total_liabilities": 54941,
                   "operating_cash_flow": 14747},
        },
    },
    "Apple": {
        "fiscal_year_end": "late September",
        "unit": "USD millions",
        "years": {
            2023: {"revenue": 383285, "net_income": 96995,
                   "total_assets": 352583, "total_liabilities": 290437,
                   "operating_cash_flow": 110543},
            2024: {"revenue": 391035, "net_income": 93736,
                   "total_assets": 364980, "total_liabilities": 308030,
                   "operating_cash_flow": 118254},
            2025: {"revenue": 416161, "net_income": 112010,
                   "total_assets": 359241, "total_liabilities": 285508,
                   "operating_cash_flow": 111482},
        },
    },
}

FINANCIALS_SOURCE = (
    "Source: SEC EDGAR 10-K filings — Microsoft FY2025 filed 2025-07-30 and "
    "FY2024 filed 2024-07-30; Tesla 10-K 2025 filed 2026-01-29 and 2024 filed "
    "2025-01-30; Apple FY2025 filed 2025-10-31 and FY2024 filed 2024-10-31."
)


def derived_metrics(year_data, prev_year_data=None):
    """Ratios for one company-year. All inputs are $ millions."""
    revenue = year_data["revenue"]
    net_income = year_data["net_income"]
    assets = year_data["total_assets"]
    liabilities = year_data["total_liabilities"]
    equity = assets - liabilities
    out = {
        "net_margin_pct": round(net_income / revenue * 100, 2),
        "equity": equity,
        "roa_pct": round(net_income / assets * 100, 2),
        "liabilities_to_equity": round(liabilities / equity, 2),
    }
    if prev_year_data is not None:
        out["revenue_growth_pct"] = round(
            (revenue - prev_year_data["revenue"]) / prev_year_data["revenue"] * 100, 2)
        out["net_income_growth_pct"] = round(
            (net_income - prev_year_data["net_income"]) / prev_year_data["net_income"] * 100, 2)
    return out

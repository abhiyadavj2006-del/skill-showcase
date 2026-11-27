"""Rule-based financial chatbot (fresh implementation).

Answers predefined questions about Microsoft, Tesla and Apple 2023-2025
financials (SEC EDGAR 10-K figures in data.py). Standard library only:
keyword matching, no ML, no live data, no external APIs.

This is a re-implementation of the chatbot logic built for the BCG GenAI
simulation, written in a new class-based structure with a small rule
pipeline (comparison -> change over time -> margin/growth -> direct value).
"""
from data import FINANCIALS

YEARS = (2023, 2024, 2025)
LATEST_YEAR = 2025
PREVIOUS_YEAR = 2024

# phrase -> (data key, display label)
METRICS = {
    "operating cash flow": ("operating_cash_flow", "operating cash flow"),
    "total liabilities": ("total_liabilities", "total liabilities"),
    "total assets": ("total_assets", "total assets"),
    "net income": ("net_income", "net income"),
    "revenue": ("revenue", "total revenue"),
}

UNKNOWN_REPLY = "Sorry, I can only provide information on predefined queries."


def _money(value):
    """Format a $ millions figure, e.g. 281724 -> $281,724 million."""
    return "${:,} million".format(value)


class FinancialChatbot:
    """Keyword-matching chatbot over the FINANCIALS table."""

    def __init__(self, data=None):
        self.data = data if data is not None else FINANCIALS

    # -- detectors -----------------------------------------------------
    def _detect_company(self, text):
        for company in self.data:
            if company.lower() in text:
                return company
        return None

    def _detect_metric(self, text):
        for phrase, (key, label) in METRICS.items():
            if phrase in text:
                return key, label
        return None, None

    def _detect_year(self, text):
        for year in YEARS:
            if str(year) in text:
                return year
        return None

    # -- rules ---------------------------------------------------------
    def _comparison(self, text):
        """'Which company had the highest revenue/net income in 2025?'"""
        if "highest" not in text:
            return None
        metric_key, metric_label = self._detect_metric(text)
        if metric_key is None:
            return None
        year = self._detect_year(text) or LATEST_YEAR
        ranked = sorted(
            self.data.items(),
            key=lambda item: item[1]["years"][year][metric_key],
            reverse=True,
        )
        top_name, top_data = ranked[0]
        rest = ", ".join(
            "{} ({})".format(name, _money(data["years"][year][metric_key]))
            for name, data in ranked[1:]
        )
        return "{} had the highest {} in {} with {}, followed by {}.".format(
            top_name, metric_label, year,
            _money(top_data["years"][year][metric_key]), rest)

    def _change_over_time(self, text, company, metric_key, metric_label):
        """'How has Microsoft's net income changed over the last year?'"""
        if "change" not in text and "changed" not in text:
            return None
        new = self.data[company]["years"][LATEST_YEAR][metric_key]
        old = self.data[company]["years"][PREVIOUS_YEAR][metric_key]
        diff = new - old
        pct = diff / old * 100
        direction = "increased" if diff >= 0 else "decreased"
        return "{}'s {} {} by {} ({:+.1f}%), from {} in {} to {} in {}.".format(
            company, metric_label, direction, _money(abs(diff)), pct,
            _money(old), PREVIOUS_YEAR, _money(new), LATEST_YEAR)

    def _margin_or_growth(self, text, company):
        """'What is Apple's net margin in 2025?' / revenue growth questions."""
        year = self._detect_year(text) or LATEST_YEAR
        row = self.data[company]["years"][year]
        if "margin" in text:
            margin = row["net_income"] / row["revenue"] * 100
            return "{}'s net margin in {} was {:.2f}%.".format(
                company, year, margin)
        if "growth" in text and year > YEARS[0]:
            prev = self.data[company]["years"][year - 1]
            growth = (row["revenue"] - prev["revenue"]) / prev["revenue"] * 100
            return "{}'s revenue growth in {} was {:+.2f}%.".format(
                company, year, growth)
        return None

    def _direct_value(self, text, company, metric_key, metric_label):
        year = self._detect_year(text)
        if year is None:
            return None
        value = self.data[company]["years"][year][metric_key]
        return "{}'s {} in {} was {}.".format(
            company, metric_label, year, _money(value))

    # -- public --------------------------------------------------------
    def answer(self, message):
        """Return the reply for one user message."""
        if not isinstance(message, str):
            return UNKNOWN_REPLY
        text = message.lower().strip()
        if not text:
            return UNKNOWN_REPLY

        comparison = self._comparison(text)
        if comparison is not None:
            return comparison

        company = self._detect_company(text)
        if company is None:
            return UNKNOWN_REPLY

        margin_or_growth = self._margin_or_growth(text, company)
        if margin_or_growth is not None:
            return margin_or_growth

        metric_key, metric_label = self._detect_metric(text)
        if metric_key is None:
            return UNKNOWN_REPLY

        changed = self._change_over_time(text, company, metric_key, metric_label)
        if changed is not None:
            return changed

        return self._direct_value(text, company, metric_key, metric_label) or UNKNOWN_REPLY


# Module-level convenience wrapper (used by the API).
_default_bot = FinancialChatbot()


def answer(message):
    return _default_bot.answer(message)

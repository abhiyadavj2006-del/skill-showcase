"""Rule-based phishing-risk analyser for the skill-showcase API.

Approach (from the Mastercard Cybersecurity job simulation):
phishing emails are scored by the same signals the simulation's training
deck teaches — fake urgency, lookalike senders, malicious links and
attachments, credential harvesting — and the advice follows the deck's
Stop-Check-Report routine. Nothing here is ML and nothing phones home:
every check is a plain string/URL rule over the submitted email.

Scoring: each triggered check adds points (0-100 total).
    score >= 60  -> High
    score >= 30  -> Medium
    otherwise    -> Low
"""
import re
from urllib.parse import urlparse

# Phrases that pressure the reader into acting before thinking.
URGENCY_PHRASES = (
    "urgent",
    "act now",
    "verify now",
    "verify your account",
    "account will be closed",
    "account will be suspended",
    "suspended",
    "locked",
    "immediately",
    "final warning",
    "payment failed",
    "security alert",
)

# Well-known brands and the domain they really send from. A display name
# that claims one of these brands while the mail comes from anywhere else
# is a mismatch.
BRAND_DOMAINS = {
    "mastercard": "mastercard.com",
    "visa": "visa.com",
    "google": "google.com",
    "microsoft": "microsoft.com",
    "apple": "apple.com",
    "amazon": "amazon.com",
    "paypal": "paypal.com",
    "netflix": "netflix.com",
    "facebook": "facebook.com",
    "instagram": "instagram.com",
    "linkedin": "linkedin.com",
    "chase": "chase.com",
    "hsbc": "hsbc.com",
}

# Free mailbox providers: fine for a person, a red flag when the display
# name claims to be a company team ("IT Service Desk", "Support Team").
FREE_MAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com",
    "protonmail.com", "icloud.com", "mail.com", "yandex.com", "gmx.com",
}

CORPORATE_DISPLAY_NAMES = (
    "it service desk", "it support", "support team", "security team",
    "help desk", "helpdesk", "customer support", "customer service",
    "admin team", "billing team", "accounts team", "service desk",
)

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "rb.gy", "cutt.ly", "shorturl.at", "tiny.cc",
    "rebrand.ly", "bl.ink", "s.id",
}

# Attachments that can run code when opened.
RISKY_EXTENSIONS = (
    ".exe", ".scr", ".bat", ".cmd", ".js", ".vbs", ".ps1", ".jar",
    ".msi", ".com", ".pif", ".hta", ".cpl", ".wsf", ".jse",
)

GENERIC_GREETINGS = (
    "dear customer", "dear user", "dear valued customer", "hello user",
    "dear client", "dear account holder",
)

CREDENTIAL_PHRASES = (
    "password", "enter your credentials", "confirm your password",
    "verify your password", "login details", "otp",
    "one-time password", "one time password", "security code",
    "account details", "bank details", "credit card",
)

LOGIN_WORDS = ("login", "verify", "password", "account", "signin", "sign-in")

IPV4_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")

# The training deck's routine, returned as advice with every analysis.
ADVICE = [
    "STOP — if an email rushes you, asks for a password, or feels unexpected, do not click in a hurry.",
    "CHECK — hover over the link to see the real address, check the sender's full email address, and look for spelling or domain tricks.",
    "REPORT — use the Report Phishing button or forward it to the security team; reporting protects everyone.",
]


def _parse_sender(sender):
    """Split 'Display Name <user@domain>' into (display_name, domain)."""
    display = sender
    address = sender
    match = re.search(r"<([^<>]+)>", sender)
    if match:
        address = match.group(1).strip()
        display = sender[: match.start()].strip().strip('"')
    domain = address.rsplit("@", 1)[-1].strip().lower() if "@" in address else ""
    return display, domain


def _brand_mismatch(display_name, domain):
    """A brand in the display name sent from a different domain."""
    lowered = display_name.lower()
    for brand, real in BRAND_DOMAINS.items():
        if brand in lowered and domain and domain != real \
                and not domain.endswith("." + real):
            return brand, real
    return None


def _check_sender(display_name, domain, points, reasons):
    mismatch = _brand_mismatch(display_name, domain)
    if mismatch:
        brand, real = mismatch
        points += 25
        reasons.append(
            "Sender claims to be '{}' but the mail comes from '{}', not '{}'."
            .format(brand, domain, real))
    elif domain in FREE_MAIL_DOMAINS and any(
            name in display_name.lower() for name in CORPORATE_DISPLAY_NAMES):
        points += 15
        reasons.append(
            "Sender claims to be a company team ('{}') but uses a free mailbox domain ('{}')."
            .format(display_name, domain))
    return points


def _check_urgency(text, points, reasons):
    lowered = text.lower()
    found = [p for p in URGENCY_PHRASES if p in lowered]
    if found:
        points += 20
        reasons.append(
            "Urgency/threat language: {}.".format(", ".join(repr(p) for p in found[:3])))
    return points


def _check_links(links, points, reasons):
    shortener = ip_host = lookalike = http_login = None
    for link in links:
        try:
            parsed = urlparse(link if "://" in link else "https://" + link)
        except ValueError:
            continue
        host = (parsed.hostname or "").lower()
        if not host:
            continue
        if host in URL_SHORTENERS and shortener is None:
            shortener = link
        if IPV4_RE.match(host) and ip_host is None:
            ip_host = link
        for brand, real in BRAND_DOMAINS.items():
            if brand in host and host != real and not host.endswith("." + real):
                if lookalike is None:
                    lookalike = (link, brand, real)
                break
        if parsed.scheme == "http" and http_login is None and any(
                word in link.lower() for word in LOGIN_WORDS):
            http_login = link
    if shortener is not None:
        points += 20
        reasons.append("Link uses a URL shortener, hiding the real destination: {}."
                       .format(shortener))
    if ip_host is not None:
        points += 25
        reasons.append("Link points at a raw IP address instead of a domain name: {}."
                       .format(ip_host))
    if lookalike is not None:
        link, brand, real = lookalike
        points += 20
        reasons.append(
            "Link domain looks like '{}' but is not '{}': {}."
            .format(brand, real, link))
    if http_login is not None:
        points += 15
        reasons.append(
            "Login/verify link uses plain http, not https: {}.".format(http_login))
    return points


def _check_attachments(attachments, points, reasons):
    risky = [a for a in attachments
             if any(a.lower().endswith(ext) for ext in RISKY_EXTENSIONS)]
    if risky:
        points += 20
        reasons.append(
            "Attachment can run code when opened: {}.".format(", ".join(risky)))
    return points


def _check_greeting_and_credentials(body, points, reasons):
    lowered = body.lower()
    greeting = any(g in lowered for g in GENERIC_GREETINGS)
    asks_credentials = any(p in lowered for p in CREDENTIAL_PHRASES)
    if greeting and asks_credentials:
        points += 15
        reasons.append(
            "Generic greeting ('Dear Customer' style) combined with a request for "
            "credentials.")
    return points


def analyse_email(email):
    """Analyse one email dict and return score, level, reasons and advice.

    email: {"sender": str, "subject": str, "body": str,
            "links": [str, ...], "attachments": [str, ...]}
    links/attachments are optional.
    """
    sender = email.get("sender", "")
    subject = email.get("subject", "")
    body = email.get("body", "")
    links = email.get("links", []) or []
    attachments = email.get("attachments", []) or []

    display_name, domain = _parse_sender(sender)
    points = 0
    reasons = []
    points = _check_sender(display_name, domain, points, reasons)
    points = _check_urgency(subject + "\n" + body, points, reasons)
    points = _check_links(links, points, reasons)
    points = _check_attachments(attachments, points, reasons)
    points = _check_greeting_and_credentials(body, points, reasons)

    score = min(100, points)
    level = "High" if score >= 60 else ("Medium" if score >= 30 else "Low")
    return {
        "score": score,
        "level": level,
        "reasons": reasons,
        "advice": list(ADVICE),
    }

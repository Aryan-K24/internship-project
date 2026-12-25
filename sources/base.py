"""Shared HTTP utilities and normalization helpers for source connectors."""

import html
import re
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, application/xml, */*",
}


def fetch_json(url: str, timeout: int = 12):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def fetch_text(url: str, timeout: int = 12) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code == 200:
            return resp.text
    except Exception:
        return ""
    return ""


def clean_html(raw: str, max_len: int = 500) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len]


def is_early_career_title(title: str) -> bool:
    tl = (title or "").lower()
    return any(
        w in tl
        for w in [
            "intern", "internship", "fellow", "fellowship", "trainee",
            "apprentice", "summer", "co-op", "coop", "junior", "graduate",
            "analyst", "associate", "writer", "editor", "researcher",
        ]
    )

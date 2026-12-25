"""Direct company ATS public JSON APIs: Greenhouse & Lever."""

from sources.base import fetch_json, clean_html

# Curated startups & global/Indian companies exposing official public Greenhouse boards
_GREENHOUSE_BOARDS = [
    ("razorpay", "Razorpay", "India"),
    ("groww", "Groww", "India"),
    ("postman", "Postman", "India"),
    ("browserstack", "BrowserStack", "India"),
    ("figma", "Figma", "Global"),
    ("stripe", "Stripe", "Global"),
    ("anthropic", "Anthropic", "Global"),
    ("scaleai", "Scale AI", "Global"),
    ("notion", "Notion", "Global"),
    ("airbnb", "Airbnb", "Global"),
]

_LEVER_BOARDS = [
    ("swiggy", "Swiggy", "India"),
    ("cred", "CRED", "India"),
    ("meesho", "Meesho", "India"),
    ("palantir", "Palantir", "Global"),
]


def _is_intern_role(title: str) -> bool:
    tl = (title or "").lower()
    return any(w in tl for w in ["intern", "internship", "fellow", "fellowship", "apprentice", "trainee", "co-op"])


def fetch_ats_boards(limit: int = 40) -> list[dict]:
    results = []

    for slug, org, region_hint in _GREENHOUSE_BOARDS:
        data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true", timeout=8)
        if not data or not isinstance(data.get("jobs"), list):
            continue
        for job in data["jobs"]:
            title = job.get("title", "")
            if not _is_intern_role(title):
                continue
            loc = (job.get("location") or {}).get("name") or region_hint
            results.append({
                "title": title,
                "organization": org,
                "domain": "",
                "opp_type": "Industry",
                "location": loc,
                "region": region_hint,
                "stipend": "Competitive Paid Internship",
                "eligibility": "Open to Students / New Grads",
                "url": job.get("absolute_url", ""),
                "source": "Greenhouse ATS",
                "description": clean_html(job.get("content", "")),
            })

    for slug, org, region_hint in _LEVER_BOARDS:
        data = fetch_json(f"https://api.lever.co/v0/postings/{slug}?mode=json", timeout=8)
        if not isinstance(data, list):
            continue
        for job in data:
            title = job.get("text", "")
            if not _is_intern_role(title):
                continue
            cats = job.get("categories") or {}
            loc = cats.get("location") or region_hint
            results.append({
                "title": title,
                "organization": org,
                "domain": "",
                "opp_type": "Industry",
                "location": loc,
                "region": region_hint,
                "stipend": "Competitive Paid Internship",
                "eligibility": "Open to Students",
                "url": job.get("hostedUrl", ""),
                "source": "Lever ATS",
                "description": clean_html(job.get("descriptionPlain") or job.get("description", "")),
            })

    return results[:limit]

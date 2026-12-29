"""Direct company ATS public JSON APIs: Greenhouse, Lever & Ashby."""

from sources.base import fetch_json, clean_html, is_strict_intern_title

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
    ("waymo", "Waymo", "Global"),
    ("spacex", "SpaceX", "Global"),
    ("databricks", "Databricks", "Global"),
    ("robinhood", "Robinhood", "Global"),
    ("coinbase", "Coinbase", "Global"),
    ("duolingo", "Duolingo", "Global"),
    ("pinterest", "Pinterest", "Global"),
    ("roblox", "Roblox", "Global"),
    ("mongodb", "MongoDB", "Global"),
    ("wikimedia", "Wikimedia Foundation", "Global"),
]

_LEVER_BOARDS = [
    ("swiggy", "Swiggy", "India"),
    ("cred", "CRED", "India"),
    ("meesho", "Meesho", "India"),
    ("palantir", "Palantir", "Global"),
]

_ASHBY_BOARDS = [
    ("perplexity", "Perplexity AI", "Global"),
    ("modal", "Modal Labs", "Global"),
    ("linear", "Linear", "Global"),
    ("ramp", "Ramp", "Global"),
]


def fetch_ats_boards(limit: int = 120) -> list[dict]:
    results = []

    for slug, org, region_hint in _GREENHOUSE_BOARDS:
        data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true", timeout=8)
        if not data or not isinstance(data.get("jobs"), list):
            continue
        per_board = 0
        for job in data["jobs"]:
            title = job.get("title", "")
            if not is_strict_intern_title(title):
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
            per_board += 1
            if per_board >= 10:
                break

    for slug, org, region_hint in _LEVER_BOARDS:
        data = fetch_json(f"https://api.lever.co/v0/postings/{slug}?mode=json", timeout=8)
        if not isinstance(data, list):
            continue
        for job in data:
            title = job.get("text", "")
            if not is_strict_intern_title(title):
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

    for slug, org, region_hint in _ASHBY_BOARDS:
        data = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}", timeout=8)
        if not data or not isinstance(data.get("jobs"), list):
            continue
        for job in data["jobs"]:
            title = job.get("title", "")
            if not is_strict_intern_title(title):
                continue
            loc = job.get("location") or region_hint
            results.append({
                "title": title,
                "organization": org,
                "domain": "",
                "opp_type": "Industry",
                "location": loc,
                "region": region_hint,
                "is_remote": 1 if job.get("isRemote") else 0,
                "stipend": "Competitive Paid Internship",
                "eligibility": "Open to Students / New Grads",
                "url": job.get("jobUrl") or job.get("applyUrl") or "",
                "source": "Ashby ATS",
                "description": clean_html(job.get("descriptionPlain") or job.get("descriptionHtml", "")),
            })

    return results[:limit]

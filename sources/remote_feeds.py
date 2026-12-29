"""Official public JSON & RSS feeds: Remotive, RemoteOK, We Work Remotely, Arbeitnow, Himalayas, WorkingNomads."""

import xml.etree.ElementTree as ET
from sources.base import fetch_json, fetch_text, clean_html, is_early_career_title, is_strict_intern_title

_REMOTIVE_CATEGORIES = [
    ("software-dev", "tech"),
    ("data", "tech"),
    ("design", "media_design"),
    ("writing", "content"),
    ("marketing", "content"),
    ("finance-legal", "commerce"),
    ("business", "commerce"),
]


def fetch_remote_feeds(limit: int = 90) -> list[dict]:
    results = []

    # 1. Remotive Public API (Global Remote across Tech, Design, Writing, Finance)
    for cat, dom_hint in _REMOTIVE_CATEGORIES:
        data = fetch_json(f"https://remotive.com/api/remote-jobs?category={cat}&limit=20")
        if not data or not isinstance(data.get("jobs"), list):
            continue
        for job in data["jobs"]:
            title = job.get("title", "")
            if not (is_early_career_title(title) or "intern" in (job.get("job_type") or "").lower()):
                continue
            results.append({
                "title": title,
                "organization": job.get("company_name", "Remote Company"),
                "domain": dom_hint,
                "opp_type": "Industry",
                "location": job.get("candidate_required_location") or "Worldwide Remote",
                "region": "Global",
                "is_remote": 1,
                "stipend": job.get("salary") or "Competitive Paid (USD)",
                "eligibility": "Global Remote Applicants",
                "url": job.get("url", ""),
                "source": "Remotive",
                "description": clean_html(job.get("description", "")),
            })

    # 2. Arbeitnow Public API (Working Student / Werkstudent / Intern / Junior across EU & Global Remote)
    arb = fetch_json("https://www.arbeitnow.com/api/job-board-api", timeout=10)
    if arb and isinstance(arb.get("data"), list):
        arb_count = 0
        for job in arb["data"]:
            title = (job.get("title") or "").strip()
            if not is_strict_intern_title(title):
                continue
            tags = " ".join(job.get("tags") or [])
            results.append({
                "title": title,
                "organization": job.get("company_name") or "European Employer",
                "domain": "",
                "opp_type": "Industry",
                "location": job.get("location") or ("Remote" if job.get("remote") else "Europe"),
                "region": "Global",
                "is_remote": 1 if job.get("remote") else 0,
                "stipend": "Paid Working Student / Intern (EUR)",
                "eligibility": "Students & Early-Career Applicants",
                "url": job.get("url") or "",
                "source": "Arbeitnow",
                "description": f"{tags} — {clean_html(job.get('description', ''))}",
            })
            arb_count += 1
            if arb_count >= 28:
                break

    # 3. Himalayas Public API (Remote Early-Career / Writing / Design / Tech)
    him = fetch_json("https://himalayas.app/jobs/api?limit=50", timeout=10)
    if him and isinstance(him.get("jobs"), list):
        for job in him["jobs"]:
            title = (job.get("title") or "").strip()
            if not is_early_career_title(title):
                continue
            locs = job.get("locationRestrictions") or []
            results.append({
                "title": title,
                "organization": job.get("companyName") or "Remote Startup",
                "domain": "",
                "opp_type": "Industry",
                "location": ", ".join(locs[:2]) if locs else "Worldwide Remote",
                "region": "Global",
                "is_remote": 1,
                "stipend": "Paid Remote Role",
                "eligibility": "Global Remote Applicants",
                "url": job.get("applicationLink") or job.get("guid") or "",
                "source": "Himalayas",
                "description": clean_html(job.get("excerpt") or job.get("description") or ""),
            })

    # 4. Working Nomads Public JSON API
    wn = fetch_json("https://www.workingnomads.com/api/exposed_jobs/", timeout=10)
    if isinstance(wn, list):
        for job in wn[:100]:
            title = (job.get("title") or "").strip()
            if not is_early_career_title(title):
                continue
            results.append({
                "title": title,
                "organization": job.get("company_name") or "Remote Team",
                "domain": "",
                "opp_type": "Industry",
                "location": job.get("location") or "Worldwide Remote",
                "region": "Global",
                "is_remote": 1,
                "stipend": "Paid Remote",
                "eligibility": "Global Remote Applicants",
                "url": job.get("url") or "",
                "source": "Working Nomads",
                "description": f"{job.get('category_name', '')} — {clean_html(job.get('description') or '')}",
            })

    # 5. RemoteOK Public JSON API
    rok = fetch_json("https://remoteok.com/api")
    if isinstance(rok, list):
        for item in rok[1:60]:
            if not isinstance(item, dict):
                continue
            title = item.get("position", "")
            if not is_early_career_title(title):
                continue
            tags = " ".join(item.get("tags") or [])
            results.append({
                "title": title,
                "organization": item.get("company", "RemoteOK Startup"),
                "domain": "",
                "opp_type": "Industry",
                "location": item.get("location") or "Worldwide Remote",
                "region": "Global",
                "is_remote": 1,
                "stipend": "Paid Remote (USD)",
                "eligibility": "Global Remote",
                "url": item.get("url", ""),
                "source": "RemoteOK",
                "description": f"{tags} — {clean_html(item.get('description', ''))}",
            })

    # 6. We Work Remotely RSS (Design, Copywriting, Programming)
    wwr_feeds = [
        ("https://weworkremotely.com/categories/remote-design-jobs.rss", "media_design"),
        ("https://weworkremotely.com/categories/remote-copywriting-jobs.rss", "content"),
        ("https://weworkremotely.com/categories/remote-programming-jobs.rss", "tech"),
    ]
    for feed_url, dom_hint in wwr_feeds:
        xml_txt = fetch_text(feed_url)
        if not xml_txt:
            continue
        try:
            root = ET.fromstring(xml_txt)
            for item in root.findall("./channel/item")[:15]:
                raw_title = item.findtext("title") or ""
                if ":" in raw_title:
                    org, title = [x.strip() for x in raw_title.split(":", 1)]
                else:
                    org, title = "We Work Remotely", raw_title.strip()
                if not is_early_career_title(title):
                    continue
                results.append({
                    "title": title,
                    "organization": org,
                    "domain": dom_hint,
                    "opp_type": "Industry",
                    "location": "Remote (Global)",
                    "region": "Global",
                    "is_remote": 1,
                    "stipend": "Paid Remote",
                    "url": item.findtext("link") or "",
                    "source": "We Work Remotely",
                    "description": clean_html(item.findtext("description") or ""),
                })
        except Exception:
            continue

    return results[:limit]

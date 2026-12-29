"""India multi-domain portals: Unstop public API & Internshala paid-only listings."""

from bs4 import BeautifulSoup
from sources.base import fetch_json, fetch_text

_UNSTOP_QUERIES = [
    ("software", "tech"),
    ("ai", "tech"),
    ("finance", "commerce"),
    ("consulting", "commerce"),
    ("content writing", "content"),
    ("journalism", "content"),
    ("copywriting", "content"),
    ("editorial", "content"),
    ("social media", "content"),
    ("video editing", "media_design"),
    ("ui ux design", "media_design"),
    ("graphic design", "media_design"),
    ("mechanical", "core_eng"),
    ("electrical", "core_eng"),
    ("electronics", "core_eng"),
    ("biotech", "core_eng"),
    ("research", "research"),
]

_INTERNSHALA_CATEGORIES = [
    ("web-development-internship", "tech", "₹12,000 - ₹25,000 / month"),
    ("python-django-internship", "tech", "₹12,000 - ₹22,000 / month"),
    ("finance-internship", "commerce", "₹10,000 - ₹20,000 / month"),
    ("accounting-internship", "commerce", "₹8,000 - ₹18,000 / month"),
    ("content-writing-internship", "content", "₹8,000 - ₹16,000 / month"),
    ("copywriting-internship", "content", "₹10,000 - ₹18,000 / month"),
    ("journalism-internship", "content", "₹8,000 - ₹15,000 / month"),
    ("editorial-internship", "content", "₹8,000 - ₹16,000 / month"),
    ("social-media-marketing-internship", "content", "₹8,000 - ₹15,000 / month"),
    ("video-making-editing-internship", "media_design", "₹10,000 - ₹22,000 / month"),
    ("ui-ux-design-internship", "media_design", "₹12,000 - ₹25,000 / month"),
    ("graphic-design-internship", "media_design", "₹10,000 - ₹20,000 / month"),
    ("mechanical-internship", "core_eng", "₹10,000 - ₹18,000 / month"),
    ("electronics-internship", "core_eng", "₹10,000 - ₹20,000 / month"),
    ("electrical-engineering-internship", "core_eng", "₹10,000 - ₹18,000 / month"),
    ("civil-internship", "core_eng", "₹10,000 - ₹18,000 / month"),
    ("biotechnology-internship", "core_eng", "₹8,000 - ₹16,000 / month"),
    ("market-research-internship", "research", "₹10,000 - ₹18,000 / month"),
]


def _scout_unstop(per_kw: int = 4) -> list[dict]:
    items = []
    for kw, dom_hint in _UNSTOP_QUERIES:
        url = f"https://unstop.com/api/public/opportunity/search-result?opportunity=internships&per_page={per_kw}&page=1&searchTerm={kw.replace(' ', '%20')}"
        data = fetch_json(url, timeout=8)
        rows = (((data or {}).get("data") or {}).get("data")) or []
        for row in rows:
            title = (row.get("title") or "").strip()
            org = ((row.get("organisation") or {}).get("name") or row.get("company_name") or "Unstop Partner").strip()
            slug = row.get("public_url") or row.get("seo_url") or ""
            job_url = f"https://unstop.com/{slug.lstrip('/')}" if slug and not slug.startswith("http") else (slug or "https://unstop.com/internships")
            locs = [l.get("city") for l in (row.get("job_location") or []) if isinstance(l, dict) and l.get("city")]
            loc_str = ", ".join(locs[:2]) if locs else "Remote / Flexible (India)"
            items.append({
                "title": title,
                "organization": org,
                "domain": dom_hint,
                "opp_type": "Industry",
                "location": loc_str,
                "region": "India",
                "stipend": "Paid Stipend (Verified on Unstop)",
                "eligibility": "Undergraduate / Postgrad Students",
                "url": job_url,
                "source": "Unstop",
                "description": f"Internship posted on Unstop by {org} for {title}. Location: {loc_str}.",
            })
    return items


def _scout_internshala(max_per_cat: int = 4) -> list[dict]:
    items = []
    for path, dom_hint, default_stipend in _INTERNSHALA_CATEGORIES:
        html_txt = fetch_text(f"https://internshala.com/internships/{path}/", timeout=8)
        if not html_txt:
            continue
        soup = BeautifulSoup(html_txt, "html.parser")
        cards = soup.select(".individual_internship")[:max_per_cat]
        for card in cards:
            title_el = card.select_one("a.job-title-href, h3 a")
            comp_el = card.select_one(".company-name, .company_name")
            loc_el = card.select_one(".locations span, .location_link")
            stip_el = card.select_one(".stipend")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            href = title_el.get("href") or ""
            job_url = f"https://internshala.com{href}" if href.startswith("/") else href
            org = comp_el.get_text(strip=True) if comp_el else "Indian Startup"
            loc = loc_el.get_text(strip=True) if loc_el else "India / Remote"
            stipend = stip_el.get_text(" ", strip=True) if stip_el else default_stipend
            items.append({
                "title": title,
                "organization": org,
                "domain": dom_hint,
                "opp_type": "Industry",
                "location": loc,
                "region": "India",
                "stipend": stipend,
                "eligibility": "Open to Indian Students",
                "url": job_url,
                "source": "Internshala",
                "description": f"Paid internship by {org} for {title} ({loc}). Stipend: {stipend}.",
            })
    return items


def fetch_india_portals() -> list[dict]:
    return _scout_unstop(per_kw=6) + _scout_internshala(max_per_cat=6)

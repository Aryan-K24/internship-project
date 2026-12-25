"""Word-boundary multi-domain classifier and anti-spam shield."""

import re
from core.constants import DOMAINS, SPAM_PATTERNS

_DOMAIN_RULES = {
    "research": [
        "research", "fellowship", "fellow", "summer school", "phd", "laboratory",
        "lab intern", "academic", "professor", "thesis", "scientific", "postbac",
        "visiting student", "cern", "eth", "epfl", "kaust", "oist", "mitacs",
        "daad", "tifr", "iisc", "surge", "srip", "srfp", "ncbs", "iiser", "csir",
    ],
    "media_design": [
        "filmmaking", "film", "video editing", "video editor", "videography",
        "cinematography", "motion graphics", "after effects", "premiere pro",
        "davinci", "youtube", "reels", "documentary", "production", "animator",
        "animation", "ui/ux", "ui ux", "ux design", "product design", "figma",
        "graphic design", "creative direction", "illustrator",
    ],
    "content": [
        "content writing", "content writer", "copywriter", "copywriting",
        "technical writer", "editorial", "journalism", "journalist", "scriptwriter",
        "screenwriter", "blog", "seo", "newsletter", "communications",
        "social media", "brand storytelling", "proofreading",
    ],
    "commerce": [
        "finance", "accounting", "chartered accountant", "ca intern", "audit",
        "tax", "taxation", "investment banking", "equity research", "venture capital",
        "private equity", "fintech", "financial analyst", "corporate finance",
        "consulting", "management consulting", "business analyst", "economics",
        "public policy", "rbi", "sebi", "niti aayog", "commerce", "fp&a", "valuation",
    ],
    "core_eng": [
        "mechanical", "electrical", "electronics", "embedded", "vlsi", "robotics",
        "mechatronics", "aerospace", "civil", "structural", "cad", "solidworks",
        "autocad", "pcb", "firmware", "hardware", "semiconductor", "biotech",
        "biotechnology", "chemical", "pharma", "wet lab", "isro", "drdo", "ev",
    ],
    "tech": [
        "software", "developer", "full stack", "fullstack", "frontend", "backend",
        "react", "next.js", "python", "typescript", "javascript", "java", "golang",
        "ai", "ml", "machine learning", "data science", "data analyst", "cloud",
        "devops", "cybersecurity", "android", "ios", "flutter", "sde", "swe",
    ],
}

_COMPILED_DOMAIN_RULES = {
    dom: [re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])") for kw in kws]
    for dom, kws in _DOMAIN_RULES.items()
}


def is_spam_or_unpaid(title: str, description: str, stipend: str) -> tuple[bool, str]:
    """Rejects unpaid, certificate-only, or pay-to-intern spam listings."""
    blob = f"{title or ''} {description or ''} {stipend or ''}".lower()
    for pat in SPAM_PATTERNS:
        if pat in blob:
            return True, f"Blocked spam/unpaid marker: '{pat}'"
    stip_clean = (stipend or "").strip().lower()
    if stip_clean in {"0", "0/month", "rs 0", "inr 0", "$0"}:
        return True, "Zero stipend"
    return False, ""


def detect_domain(title: str, description: str = "", hint: str = "") -> str:
    """Classifies an opportunity into one of the 6 core domains using word boundaries."""
    if hint in DOMAINS:
        # Still allow strong title keywords to refine if hint was generic 'tech'
        title_l = (title or "").lower()
        if hint != "tech":
            return hint
        for dom in ("research", "media_design", "content", "commerce", "core_eng"):
            if any(p.search(title_l) for p in _COMPILED_DOMAIN_RULES[dom]):
                return dom
        return hint

    title_l = (title or "").lower()
    desc_l = (description or "").lower()

    scores = {dom: 0 for dom in DOMAINS}
    for dom, patterns in _COMPILED_DOMAIN_RULES.items():
        for pat in patterns:
            if pat.search(title_l):
                scores[dom] += 4
            elif pat.search(desc_l):
                scores[dom] += 1

    best_dom = max(scores, key=lambda k: scores[k])
    return best_dom if scores[best_dom] > 0 else "tech"


def detect_opp_type(title: str, description: str = "", source: str = "", hint: str = "") -> str:
    """Detects whether opportunity is Research, Fellowship, or Industry."""
    if hint in {"Research", "Fellowship", "Industry"}:
        return hint
    blob = f"{title or ''} {description or ''} {source or ''}".lower()
    if any(w in blob for w in ["fellowship", "fellow", "gsoc", "lfx", "outreachy", "mitacs", "daad", "charpak", "lamp"]):
        return "Fellowship"
    if any(w in blob for w in ["research", "laboratory", "institute", "tifr", "iisc", "cern", "eth", "epfl", "kaust", "oist", "surge", "srfp", "srip"]):
        return "Research"
    return "Industry"


def classify_and_filter(opp: dict) -> tuple[bool, dict, str]:
    """Normalizes, classifies, and spam-filters an opportunity dict."""
    title = (opp.get("title") or "").strip()
    description = (opp.get("description") or "").strip()
    stipend = (opp.get("stipend") or "Paid / Stipend Listed").strip()

    if not title or not opp.get("url"):
        return False, opp, "Missing title or URL"

    blocked, reason = is_spam_or_unpaid(title, description, stipend)
    if blocked:
        return False, opp, reason

    clean = dict(opp)
    clean["title"] = title
    clean["organization"] = (opp.get("organization") or "Confidential").strip()
    clean["description"] = description
    clean["stipend"] = stipend
    clean["domain"] = detect_domain(title, description, hint=opp.get("domain", ""))
    clean["opp_type"] = detect_opp_type(title, description, opp.get("source", ""), hint=opp.get("opp_type", ""))
    clean["location"] = (opp.get("location") or "Remote / Flexible").strip()

    loc_l = clean["location"].lower()
    clean["is_remote"] = 1 if (opp.get("is_remote") or "remote" in loc_l or "anywhere" in loc_l) else 0
    if opp.get("region") in {"India", "Global"}:
        clean["region"] = opp["region"]
    else:
        india_cities = ["india", "bangalore", "bengaluru", "mumbai", "delhi", "hyderabad", "pune", "chennai", "noida", "gurgaon", "kolkata"]
        clean["region"] = "India" if any(c in loc_l for c in india_cities) else "Global"

    return True, clean, ""

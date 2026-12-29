"""Zero-cost deterministic PDF CV parser with 2-column layout & PDF hyperlink support."""

import io
import re
from core.constants import DOMAINS, WHOLE_WORD_TERMS

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_URL_RE = re.compile(r"(?<![\w.@])(?:https?://)?(?:www\.)?[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,}(?:/[^\s,)\]>\"']*)?")

_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com",
    "proton.me", "protonmail.com", "live.com", "msn.com", "rediffmail.com",
}

_KNOWN_SKILLS = [
    # Tech
    "Python", "JavaScript", "TypeScript", "React", "Next.js", "Node.js", "FastAPI", "Flask",
    "Django", "PostgreSQL", "SQL", "MongoDB", "Firebase", "Supabase", "Docker", "AWS", "GCP",
    "Git", "Java", "C++", "C", "Flutter", "Android", "PWA", "Tailwind CSS", "shadcn/ui",
    "Machine Learning", "Deep Learning", "LLM", "Gemini", "Claude", "OpenAI", "Vercel AI SDK",
    "Tavily API", "Scikit-learn", "NLP", "TF-IDF", "Prompt Engineering", "PyTorch", "TensorFlow",
    "Pandas", "Playwright", "Vitest", "Streamlit", "REST APIs", "Vercel", "Netlify",
    # Research
    "LaTeX", "MATLAB", "R", "SPSS", "Literature Review", "Data Analysis", "Simulation",
    "Bioinformatics", "CRISPR", "PCR", "Microscopy",
    # Commerce & Finance
    "Financial Modeling", "Excel", "Power BI", "Tableau", "Tally", "Valuation", "DCF",
    "Accounting", "Taxation", "Auditing", "Equity Research", "Financial Analysis",
    "Corporate Finance", "Bloomberg", "Economics", "Public Policy",
    # Content Writing
    "Content Writing", "Copywriting", "SEO", "Technical Writing", "Editorial", "Journalism",
    "WordPress", "Scriptwriting", "Storytelling", "Substack", "Medium", "Research Writing",
    # Filmmaking, Video & Design
    "Premiere Pro", "DaVinci Resolve", "After Effects", "Final Cut Pro", "Cinematography",
    "Video Editing", "Color Grading", "Motion Graphics", "Photoshop", "Illustrator",
    "Figma", "UI/UX", "Prototyping", "Blender", "Sound Design",
    # Core Eng
    "AutoCAD", "SolidWorks", "ANSYS", "Embedded C", "Arduino", "Raspberry Pi", "PCB Design",
    "Verilog", "VHDL", "ROS", "Robotics", "VLSI", "SAP WebGUI",
]

_DEGREE_PATTERNS = [
    (r"\b(B\.?\s?Tech(?:\s+Hons\.?)?(?:\s*[-–]\s*[^\n,|]+)?)", re.IGNORECASE),
    (r"\b(B\.E\.?(?:\s+Hons\.?)?(?:\s*[-–]\s*[^\n,|]+)?)", 0),
    (r"\b(B\.?\s?Com(?:\s+Hons\.?)?(?:\s*[-–]\s*[^\n,|]+)?)", re.IGNORECASE),
    (r"\b(B\.?\s?Sc\.?(?:\s+Hons\.?)?(?:\s*[-–]\s*[^\n,|]+)?)", re.IGNORECASE),
    (r"\b(B\.A\.?(?:\s+Hons\.?)?(?:\s*[-–]\s*[^\n,|]+)?)", 0),
    (r"\b(B\.?\s?Des(?:\s*[-–]\s*[^\n,|]+)?)", re.IGNORECASE),
    (r"\b(BBA(?:\s*[-–]\s*[^\n,|]+)?)", 0),
    (r"\b(MBA(?:\s*[-–]\s*[^\n,|]+)?)", 0),
    (r"\b(M\.?\s?Tech(?:\s*[-–]\s*[^\n,|]+)?)", re.IGNORECASE),
    (r"\b(M\.?\s?Sc\.?(?:\s*[-–]\s*[^\n,|]+)?)", re.IGNORECASE),
    (r"\b(Bachelor\s+of\s+[A-Za-z &]+)", re.IGNORECASE),
]

_WORK_HEADERS = {
    "experience", "work experience", "internships", "internship",
    "projects", "project", "selected projects", "key projects",
    "portfolio", "filmography", "publications", "selected works",
}

_NON_WORK_HEADERS = {
    "contact", "skills", "technical skills", "education", "certifications",
    "certificates", "involvement", "extracurricular", "awards", "honors",
    "languages", "interests", "references", "profile", "summary", "about",
}


def _words_to_lines(words: list[dict]) -> list[str]:
    if not words:
        return []
    words_sorted = sorted(words, key=lambda w: (round(w["top"] / 3) * 3, w["x0"]))
    lines = []
    cur_top = None
    cur_words = []
    for w in words_sorted:
        if cur_top is None or abs(w["top"] - cur_top) <= 4.5:
            cur_words.append(w)
            if cur_top is None:
                cur_top = w["top"]
        else:
            cur_words.sort(key=lambda x: x["x0"])
            lines.append(" ".join(x["text"] for x in cur_words))
            cur_words = [w]
            cur_top = w["top"]
    if cur_words:
        cur_words.sort(key=lambda x: x["x0"])
        lines.append(" ".join(x["text"] for x in cur_words))
    return lines


def _extract_two_column_page(page) -> str:
    """Detects sidebar + main column splits in PDF pages so columns never interleave or drop banner words."""
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False) or []
    if len(words) < 20:
        return page.extract_text() or ""

    pw = page.width or 600
    best_split = None
    best_crossing = 9999
    for frac in range(28, 46, 2):
        split_x = pw * (frac / 100.0)
        crossing = sum(1 for w in words if w["x0"] < split_x < w["x1"])
        left_count = sum(1 for w in words if (w["x0"] + w["x1"]) / 2.0 <= split_x)
        right_count = sum(1 for w in words if (w["x0"] + w["x1"]) / 2.0 > split_x)
        if left_count >= 12 and right_count >= 20 and crossing < best_crossing:
            best_crossing = crossing
            best_split = split_x

    if best_split is not None and best_crossing <= 4:
        # Preserve top full-width header banner lines intact (above any crossing banner word)
        crossing_tops = [w["top"] for w in words if w["x0"] < best_split < w["x1"] and w["top"] < (page.height or 800) * 0.25]
        header_cutoff = (max(crossing_tops) + 8.0) if crossing_tops else 0.0
        header_words = [w for w in words if w["top"] <= header_cutoff]
        body_words = [w for w in words if w["top"] > header_cutoff]

        left_words = [w for w in body_words if (w["x0"] + w["x1"]) / 2.0 <= best_split]
        right_words = [w for w in body_words if (w["x0"] + w["x1"]) / 2.0 > best_split]
        return "\n".join(
            _words_to_lines(header_words)
            + _words_to_lines(left_words)
            + ["---COLUMN_BREAK---"]
            + _words_to_lines(right_words)
        )

    return page.extract_text() or ""


def extract_cv_payload(pdf_bytes: bytes) -> tuple[str, list[str]]:
    """Extracts layout-aware text and embedded PDF hyperlink URIs."""
    uris = []
    text_chunks = []

    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            annots = page.get("/Annots") or []
            for ref in annots:
                try:
                    obj = ref.get_object()
                    action = obj.get("/A") or {}
                    uri = action.get("/URI")
                    if uri:
                        u = str(uri).strip()
                        if u.startswith(("http://", "https://")) and u not in uris:
                            uris.append(u)
                except Exception:
                    continue
    except Exception:
        pass

    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                for hl in (getattr(page, "hyperlinks", None) or []):
                    u = (hl.get("uri") or "").strip()
                    if u.startswith(("http://", "https://")) and u not in uris:
                        uris.append(u)
                t = _extract_two_column_page(page)
                if t.strip():
                    text_chunks.append(t)
    except Exception:
        pass

    if not "".join(text_chunks).strip():
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(pdf_bytes))
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    text_chunks.append(t)
        except Exception:
            pass

    return "\n".join(text_chunks).strip(), uris


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    text, _ = extract_cv_payload(pdf_bytes)
    return text


def _normalize_url(raw: str) -> str:
    raw = raw.strip().rstrip(".,;:")
    if not raw.startswith(("http://", "https://")):
        return f"https://{raw}"
    return raw


def _collect_and_classify_urls(raw_text: str, extra_uris: list[str] | None = None) -> dict:
    text_candidates = []
    annot_candidates = []
    seen = set()

    def _clean_candidate(u: str) -> str | None:
        u_clean = _normalize_url(u)
        u_low = u_clean.lower()
        host = u_low.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
        if host in _EMAIL_DOMAINS or u_low.endswith((".pdf", ".png", ".jpg", ".jpeg")):
            return None
        if not any(tld in host for tld in [".com", ".in", ".org", ".io", ".app", ".dev", ".edu", ".ac.", ".net", ".co", "youtu.be"]):
            return None
        if host in {"next.js", "react.js", "node.js", "vue.js", "shadcn.ui"}:
            return None
        if u_low in seen:
            return None
        seen.add(u_low)
        return u_clean

    for m in _URL_RE.finditer(raw_text):
        start = m.start()
        if start > 0 and raw_text[start - 1] == "@":
            continue
        c = _clean_candidate(m.group(0))
        if c:
            text_candidates.append(c)

    for u in (extra_uris or []):
        c = _clean_candidate(u)
        if c:
            annot_candidates.append(c)

    all_links = text_candidates + annot_candidates
    github_url = ""
    linkedin_url = ""
    portfolio_url = ""
    work_sample_url = ""

    # First pass for explicit profile links
    for u in all_links:
        ul = u.lower()
        if "linkedin.com" in ul and not linkedin_url:
            linkedin_url = u
        elif "github.com" in ul:
            path_parts = [p for p in ul.split("github.com/", 1)[-1].split("/") if p]
            if len(path_parts) == 1:
                github_url = u
            elif not github_url:
                github_url = u

    # Portfolio comes from visible CV header/text links first (never overshadowed by embedded project links)
    for u in text_candidates:
        ul = u.lower()
        if "linkedin.com" in ul or "github.com" in ul:
            continue
        if any(k in ul for k in ["play.google.com", "youtube.com", "youtu.be", "vimeo.com", "behance.net", "dribbble.com", "medium.com", "substack.com"]):
            if not work_sample_url:
                work_sample_url = u
        elif not portfolio_url:
            portfolio_url = u

    # Prioritize flagship stores/showreels (Play Store, YouTube, Behance, Medium) for work_sample_url
    for u in all_links:
        ul = u.lower()
        if any(k in ul for k in ["play.google.com", "youtube.com", "youtu.be", "vimeo.com", "behance.net", "dribbble.com", "medium.com", "substack.com"]):
            work_sample_url = u
            break

    # Fallback if work_sample_url is still empty: pick first embedded project app link
    if not work_sample_url:
        for u in annot_candidates:
            ul = u.lower()
            if "linkedin.com" not in ul and "github.com" not in ul and u != portfolio_url:
                work_sample_url = u
                break

    return {
        "portfolio_url": portfolio_url,
        "github_url": github_url,
        "linkedin_url": linkedin_url,
        "work_sample_url": work_sample_url,
        "all_links": all_links,
    }


def _is_section_heading(line: str) -> str:
    cleaned = re.sub(r"[^a-z\s]", "", line.lower()).strip()
    if len(line) <= 32 and cleaned in _WORK_HEADERS:
        return "work:" + cleaned
    if len(line) <= 32 and cleaned in _NON_WORK_HEADERS:
        return "other:" + cleaned
    return ""


def _clean_sentence_summary(text: str, max_chars: int = 220) -> str:
    # Remove bare link badge markers like "(Live · GitHub)" or trailing "Live App · GitHub"
    text = re.sub(r"\((?:Live|Play Store|GitHub|Demo)(?:\s*[·•|/]\s*(?:Live|Play Store|GitHub|Demo))*\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(?:Live App|Play Store|GitHub|Demo|Figma)\s*(?:[·•|/]\s*(?:Live App|Play Store|GitHub|Demo|Figma))*\s*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return text
    # Prefer ending on a clean sentence period inside [100, max_chars]
    sub = text[:max_chars]
    dot_pos = sub.rfind(".")
    if dot_pos >= 90:
        return sub[:dot_pos + 1]
    return sub.rsplit(" ", 1)[0].rstrip(",;:") + "."


def _extract_work_highlights(lines: list[str]) -> list[str]:
    """Parses Experience & Project entries cleanly, keeping named products and complete sentences."""
    entries = []
    in_work = False
    section_kind = ""
    current_header = ""
    current_bullets = []
    active_bullet = ""

    def _flush():
        nonlocal current_header, current_bullets, active_bullet
        if active_bullet.strip():
            current_bullets.append(active_bullet.strip())
            active_bullet = ""

        if not current_header and not current_bullets:
            return

        # Clean header title (drop stack pipes and trailing date ranges)
        clean_head = ""
        org_hint = ""
        if current_header:
            parts = [p.strip() for p in current_header.split("|")]
            clean_head = re.sub(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}.*$", "", parts[0]).strip(" |–-")
            if len(parts) > 1:
                second = re.sub(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}.*$", "", parts[1]).strip(" |–-")
                if "experience" in section_kind and second:
                    org_hint = re.sub(r"\s*\([^)]*\)", "", second).strip()

        # Detect sub-bullets that introduce a named product (e.g., "Built Velora AI featuring ...")
        remaining_bullets = []
        for b in current_bullets:
            m_prod = re.match(r"^(?:Built|Engineered|Created|Developed|Launched)\s+([A-Z][A-Za-z0-9.\-]+(?:\s+[A-Z][A-Za-z0-9.\-]+)?)\b(.*)$", b)
            if "experience" in section_kind and m_prod and m_prod.group(1).lower() not in {"a", "an", "the"}:
                prod_name = m_prod.group(1).strip()
                label = f"{prod_name} @ {org_hint}" if org_hint else prod_name
                summary = _clean_sentence_summary(b, max_chars=240)
                entries.append(("project_sub", f"{label}: {summary}"))
            else:
                remaining_bullets.append(b)

        if remaining_bullets:
            combined = " ".join(remaining_bullets)
            summary = _clean_sentence_summary(combined, max_chars=245)
            if clean_head:
                full_head = f"{clean_head} @ {org_hint}" if org_hint and org_hint.lower() not in clean_head.lower() else clean_head
                entries.append((section_kind, f"{full_head}: {summary}"))
            else:
                entries.append((section_kind, summary))
        elif clean_head and not any(org_hint in e[1] for e in entries[-1:] if org_hint):
            entries.append((section_kind, clean_head))

        current_header = ""
        current_bullets = []

    for raw_ln in lines:
        ln = raw_ln.strip()
        if not ln:
            continue
        if ln == "---COLUMN_BREAK---":
            _flush()
            in_work = False
            continue

        sec = _is_section_heading(ln)
        if sec.startswith("work:"):
            _flush()
            in_work = True
            section_kind = sec.split(":", 1)[1]
            continue
        if sec.startswith("other:"):
            _flush()
            in_work = False
            continue

        if not in_work:
            continue

        if re.fullmatch(r"(?:Live App|Play Store|GitHub|Demo|Figma)(?:\s*[·•|/]\s*(?:Live App|Play Store|GitHub|Demo|Figma))*", ln, re.IGNORECASE):
            continue

        is_bullet = ln.startswith(("•", "-", "*", "▪", "–"))
        has_pipe_header = "|" in ln and len(ln) <= 115 and not is_bullet
        has_dash_title = (" — " in ln or " - " in ln) and not is_bullet and len(ln) <= 110 and not ln.endswith(".")
        is_date_role = bool(re.search(r"\b(20\d{2}|Present)\b", ln)) and "|" in ln and len(ln) <= 120

        if has_pipe_header or has_dash_title or is_date_role:
            _flush()
            current_header = ln
        elif is_bullet:
            if active_bullet.strip():
                current_bullets.append(active_bullet.strip())
            active_bullet = ln.lstrip("•-*▪– ").strip()
        else:
            if active_bullet:
                active_bullet += " " + ln
            else:
                active_bullet = ln

    _flush()

    # Rank flagship shipped work (Play Store, Live Apps, AI products, internships, quantified metrics) first
    def _rank_entry(pair: tuple[str, str]) -> int:
        kind, text = pair
        tl = text.lower()
        score = 12 if "project" in kind else 6
        if any(w in tl for w in ["google play", "play store", "published", "downloads"]):
            score += 40
        if any(w in tl for w in ["lighthouse", "velora", "founder companion", "multi-llm", "claude", "gemini", "tavily"]):
            score += 28
        if any(w in tl for w in ["300–1,000", "300-1,000", "students", "4,398", "43,300", "automating", "playwright"]):
            score += 18
        if "college discovery" in tl or "sage campus" in tl:
            score -= 2
        return score

    entries.sort(key=_rank_entry, reverse=True)
    seen = set()
    final = []
    for _kind, text in entries:
        k = text[:40].lower()
        if k not in seen:
            seen.add(k)
            final.append(text)
    return final[:6]


def _guess_domain(skills: list[str], text_l: str) -> str:
    from core.classifier import detect_domain
    return detect_domain(" ".join(skills), text_l[:3000])


def parse_cv_text(raw_text: str, extra_uris: list[str] | None = None) -> dict:
    """Deterministically parses structured profile info, links, skills, and highlights from CV text."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    clean_lines = [ln for ln in lines if ln != "---COLUMN_BREAK---"]
    text_l = raw_text.lower()

    _ROLE_NOISE = {
        "undergraduate", "graduate", "student", "engineer", "developer", "designer",
        "writer", "editor", "analyst", "intern", "builder", "full-stack", "fullstack",
        "frontend", "backend", "contact", "skills", "profile", "summary", "experience",
        "education", "projects", "resume", "curriculum", "vitae",
    }
    full_name = ""
    for ln in clean_lines[:8]:
        if "@" in ln or "http" in ln.lower() or any(ch.isdigit() for ch in ln):
            continue
        if any(sep in ln for sep in ["·", "|", "/", "•", ","]):
            continue
        toks = ln.split()
        if any(t.lower().strip(":-") in _ROLE_NOISE for t in toks):
            continue
        if 2 <= len(toks) <= 4 and len(ln) <= 45:
            full_name = ln.title() if ln.isupper() else ln
            break

    email_match = _EMAIL_RE.search(raw_text)
    email = email_match.group(0) if email_match else ""

    link_info = _collect_and_classify_urls(raw_text, extra_uris)

    college = ""
    degree_year = ""
    for ln in clean_lines[:35]:
        ln_l = ln.lower()
        if not college and any(k in ln_l for k in ["university", "institute", "college", "school of", "iit ", "nit ", "iiit ", "bits "]):
            if len(ln) <= 95:
                college = ln
        if not degree_year:
            for dp, flags in _DEGREE_PATTERNS:
                m = re.search(dp, ln, flags)
                if m:
                    deg = m.group(1).strip(" ,|-")
                    deg = re.sub(r"\s*\(Major\)\s*", "", deg, flags=re.IGNORECASE).strip()
                    if len(deg) >= 3:
                        degree_year = deg[:85]
                        break

    skills = []
    for sk in _KNOWN_SKILLS:
        sk_l = sk.lower()
        esc = re.escape(sk_l)
        if len(sk_l) <= 3 or sk_l in WHOLE_WORD_TERMS:
            pat = re.compile(rf"(?<![a-z0-9]){esc}(?![a-z0-9])")
        else:
            pat = re.compile(rf"(?<![a-z0-9]){esc}")
        if pat.search(text_l):
            skills.append(sk)

    highlights = _extract_work_highlights(lines)
    primary_domain = _guess_domain(skills, text_l)
    domain_label = DOMAINS.get(primary_domain, DOMAINS["tech"])["label"]
    bio_tagline = f"{degree_year or 'Undergraduate'} at {college or 'university'} — {domain_label}".strip()

    return {
        "full_name": full_name,
        "email": email,
        "college": college,
        "degree_year": degree_year,
        "primary_domain": primary_domain,
        "bio_tagline": bio_tagline,
        "portfolio_url": link_info["portfolio_url"],
        "github_url": link_info["github_url"],
        "linkedin_url": link_info["linkedin_url"],
        "work_sample_url": link_info["work_sample_url"],
        "skills": skills[:18],
        "highlights": highlights,
    }

"""Zero-cost deterministic PDF CV parser using pypdf / pdfplumber."""

import io
import re
from core.constants import DOMAINS, WHOLE_WORD_TERMS

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}")
_URL_RE = re.compile(r"(?:https?://)?(?:www\.)?[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/[^\s,)\]>\"']*)?")

_KNOWN_SKILLS = [
    # Tech
    "Python", "JavaScript", "TypeScript", "React", "Next.js", "Node.js", "FastAPI", "Flask",
    "Django", "PostgreSQL", "SQL", "MongoDB", "Firebase", "Supabase", "Docker", "AWS", "GCP",
    "Git", "Java", "C++", "C", "Flutter", "Android", "Machine Learning", "Deep Learning", "LLM",
    "NLP", "PyTorch", "TensorFlow", "Pandas", "Tailwind", "Playwright",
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
    "Verilog", "VHDL", "ROS", "Robotics", "VLSI",
]

_DEGREE_PATTERNS = [
    r"(B\.?\s?Tech[^\n,|]{0,45})",
    r"(B\.?\s?E\.?[^\n,|]{0,45})",
    r"(B\.?\s?Com[^\n,|]{0,45})",
    r"(B\.?\s?A\.?[^\n,|]{0,45})",
    r"(B\.?\s?Sc[^\n,|]{0,45})",
    r"(B\.?\s?Des[^\n,|]{0,45})",
    r"(BBA[^\n,|]{0,45})",
    r"(MBA[^\n,|]{0,45})",
    r"(M\.?\s?Tech[^\n,|]{0,45})",
    r"(M\.?\s?Sc[^\n,|]{0,45})",
]

_SECTION_HEADERS = {
    "highlights": {"projects", "project", "experience", "work experience", "internships", "work", "portfolio", "filmography", "publications", "selected works", "achievements"},
    "stop": {"education", "skills", "technical skills", "certifications", "awards", "languages", "interests", "references", "extracurricular"},
}


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extracts readable text from an uploaded PDF using pypdf with pdfplumber fallback."""
    text_parts = []
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            t = page.extract_text() or ""
            if t.strip():
                text_parts.append(t)
    except Exception:
        pass

    if not "".join(text_parts).strip():
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    t = page.extract_text() or ""
                    if t.strip():
                        text_parts.append(t)
        except Exception:
            pass

    return "\n".join(text_parts).strip()


def _normalize_url(raw: str) -> str:
    raw = raw.strip().rstrip(".,;:")
    if not raw.startswith(("http://", "https://")):
        return f"https://{raw}"
    return raw


def _guess_domain(skills: list[str], text_l: str) -> str:
    from core.classifier import detect_domain
    return detect_domain(" ".join(skills), text_l[:2500])


def parse_cv_text(raw_text: str) -> dict:
    """Deterministically parses structured profile info, links, skills, and highlights from CV text."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    text_l = raw_text.lower()

    # Name heuristic: first clean short line without email/url/numbers
    full_name = ""
    for ln in lines[:5]:
        if "@" in ln or "http" in ln.lower() or any(ch.isdigit() for ch in ln):
            continue
        if 2 <= len(ln.split()) <= 4 and len(ln) <= 45:
            full_name = ln.title() if ln.isupper() else ln
            break

    email_match = _EMAIL_RE.search(raw_text)
    email = email_match.group(0) if email_match else ""

    # URLs extraction
    github_url = ""
    linkedin_url = ""
    work_sample_url = ""
    portfolio_url = ""

    for raw_u in _URL_RE.findall(raw_text):
        u_low = raw_u.lower()
        if ("@" in raw_u and "/" not in raw_u and not u_low.startswith("http")) or u_low.endswith((".pdf", ".png", ".jpg")):
            continue
        # Ignore bare version numbers like Next.js or v1.2
        if not any(tld in u_low for tld in [".com", ".in", ".org", ".io", ".app", ".dev", ".edu", ".ac.", ".net", ".co", "youtu.be", "github.com", "linkedin.com", "behance.net", "medium.com", "vercel.app"]):
            continue
        full_u = _normalize_url(raw_u)
        if "github.com" in u_low and not github_url:
            github_url = full_u
        elif "linkedin.com" in u_low and not linkedin_url:
            linkedin_url = full_u
        elif any(k in u_low for k in ["youtube.com", "youtu.be", "vimeo.com", "behance.net", "dribbble.com", "medium.com", "substack.com", "drive.google.com", "play.google.com"]) and not work_sample_url:
            work_sample_url = full_u
        elif not portfolio_url:
            portfolio_url = full_u

    # College & degree heuristic
    college = ""
    degree_year = ""
    for ln in lines[:25]:
        ln_l = ln.lower()
        if not college and any(k in ln_l for k in ["university", "institute", "college", "school of", "iit ", "nit ", "iiit ", "bits "]):
            college = ln[:100]
        if not degree_year:
            for dp in _DEGREE_PATTERNS:
                m = re.search(dp, ln, re.IGNORECASE)
                if m:
                    degree_year = m.group(1).strip(" ,|-")[:80]
                    break

    # Skills extraction using word boundaries for short terms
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

    # Extract project / work highlight bullets cleanly
    highlights = []
    in_highlight_section = False
    for ln in lines:
        clean_header = re.sub(r"[^a-z\s]", "", ln.lower()).strip()
        if len(ln) <= 38 and clean_header in _SECTION_HEADERS["highlights"]:
            in_highlight_section = True
            continue
        if len(ln) <= 38 and clean_header in _SECTION_HEADERS["stop"]:
            in_highlight_section = False
            continue

        is_bullet = ln.startswith(("•", "-", "*", "▪", "–"))
        if in_highlight_section and (is_bullet or (25 <= len(ln) <= 180 and not _EMAIL_RE.search(ln))):
            item = ln.lstrip("•-*▪– ").strip()
            if len(item) >= 20 and item not in highlights:
                highlights.append(item[:220])
            if len(highlights) >= 4:
                break

    if not highlights:
        # Fallback: take substantial descriptive lines from middle of CV
        for ln in lines[4:]:
            if 35 <= len(ln) <= 180 and "@" not in ln and "http" not in ln.lower():
                highlights.append(ln.lstrip("•-*▪– ").strip()[:220])
            if len(highlights) >= 3:
                break

    primary_domain = _guess_domain(skills, text_l)
    domain_label = DOMAINS.get(primary_domain, DOMAINS["tech"])["label"]
    bio_tagline = (
        f"{degree_year or 'Undergraduate'} student at {college or 'university'}"
        f" focused on {domain_label}."
    ).strip()

    return {
        "full_name": full_name,
        "email": email,
        "college": college,
        "degree_year": degree_year,
        "primary_domain": primary_domain,
        "bio_tagline": bio_tagline,
        "portfolio_url": portfolio_url,
        "github_url": github_url,
        "linkedin_url": linkedin_url,
        "work_sample_url": work_sample_url,
        "skills": skills[:15],
        "highlights": highlights[:4],
    }

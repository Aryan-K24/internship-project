"""Zero-cost auto-reflecting multi-domain cold email, hook, and motivation letter engine."""

import json
import re
from core.constants import DOMAINS

_DOMAIN_VOICE = {
    "tech": {
        "identity": "ships production software beyond textbook exercises",
        "value_prop": "ownership-driven full-stack velocity, clean architecture, and product rigor",
        "ask": "I'd love 10 minutes to discuss how I can contribute to {company}'s engineering goals from week one.",
    },
    "research": {
        "identity": "pairs analytical rigor with hands-on experimental implementation",
        "value_prop": "careful methodology, reproducible code/analysis, and deep curiosity",
        "ask": "I would be grateful for the chance to discuss supporting your lab's ongoing research.",
    },
    "commerce": {
        "identity": "combines quantitative rigor with practical market and policy awareness",
        "value_prop": "clean financial analysis, structured commercial thinking, and sharp execution",
        "ask": "I would welcome a brief conversation about contributing to your team this cycle.",
    },
    "content": {
        "identity": "turns complex ideas into high-clarity, audience-first writing",
        "value_prop": "research-backed storytelling, crisp editorial judgment, and reliable turnaround",
        "ask": "I'd love to share sample pieces or discuss how I can strengthen {company}'s editorial output.",
    },
    "media_design": {
        "identity": "crafts high-retention visual stories and intuitive product interfaces",
        "value_prop": "visual pacing, design sensibility, and audience-focused creative execution",
        "ask": "I'd love to walk you through my showreel and discuss how I can elevate {company}'s visual work.",
    },
    "core_eng": {
        "identity": "bridges engineering theory with hands-on prototyping and lab testing",
        "value_prop": "systematic troubleshooting, CAD/hardware discipline, and build reliability",
        "ask": "I would welcome a quick chat about contributing to your engineering and testing workflows.",
    },
}


def _safe_list(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str):
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except Exception:
            pass
        return [ln.strip() for ln in val.splitlines() if ln.strip()]
    return []


def _format_links(profile: dict) -> str:
    links = []
    if profile.get("work_sample_url"):
        lbl = "Play Store / Live Work" if "play.google" in profile["work_sample_url"].lower() else "Featured Work / Showreel"
        links.append(f"• {lbl}: {profile['work_sample_url']}")
    if profile.get("portfolio_url"):
        links.append(f"• Portfolio: {profile['portfolio_url']}")
    if profile.get("github_url"):
        links.append(f"• GitHub: {profile['github_url']}")
    if profile.get("linkedin_url"):
        links.append(f"• LinkedIn: {profile['linkedin_url']}")
    return "\n".join(links) if links else "• Add your Portfolio, GitHub, Play Store or Showreel links in CV Studio"


def _extract_short_label(highlight: str) -> str:
    head = highlight.split(":", 1)[0].strip()
    head = head.split("—", 1)[0].strip()
    return head[:42].strip()


def _compact_hook_phrase(highlight: str) -> str:
    """Turns a full highlight into a punchy 10-14 word proof phrase for a true 2-sentence pitch."""
    label = _extract_short_label(highlight)
    body = highlight.split(":", 1)[1].strip() if ":" in highlight else ""
    bl = body.lower()
    if "play store" in bl:
        return f"{label} (published on the Google Play Store)"
    if "lighthouse" in bl or "tavily" in bl or "cascading" in bl or "autopsy" in bl:
        return f"{label} (multi-LLM startup evaluator with live competitor research)"
    if "streaming" in bl:
        return f"{label} (streaming AI assistant)"
    if "300" in bl or "1,000" in bl or "sap" in bl:
        return f"{label} (Python/Playwright automation scaling to 1,000 students)"
    if "4,398" in bl or "43,300" in bl:
        return f"{label} (NLP classifier across 43,300+ reviews)"
    short_desc = " ".join(body.split()[:9]).rstrip(".,;:")
    return f"{label} ({short_desc})" if short_desc else label


def _pick_relevant_highlights(highlights: list[str], opp: dict) -> list[str]:
    if not highlights:
        return [
            "Shipped hands-on domain work end-to-end with measurable outcomes",
            "Built independent projects demonstrating fast execution and ownership",
        ]
    role_blob = f"{opp.get('title', '')} {opp.get('description', '')}".lower()
    role_words = {w for w in re.split(r"[^a-z0-9]+", role_blob) if len(w) >= 3}

    def _score(idx_h: tuple[int, str]) -> tuple[int, int]:
        idx, h = idx_h
        hl = h.lower()
        overlap = sum(1 for w in role_words if w in hl)
        proof_bonus = 0
        if any(k in hl for k in ["play store", "published", "downloads"]):
            proof_bonus += 8
        if any(k in hl for k in ["founder companion", "tavily", "lighthouse", "multi-llm"]):
            proof_bonus += 6
        if any(k in hl for k in ["velora", "streaming"]):
            proof_bonus += 5
        if any(k in hl for k in ["300", "1,000", "4,398", "automating", "intern"]):
            proof_bonus += 3
        return (overlap + proof_bonus, -idx)

    ranked = sorted(enumerate(highlights), key=_score, reverse=True)
    return [h for _i, h in ranked[:4]]


def _pick_relevant_skills(skills: list[str], opp: dict) -> str:
    if not skills:
        return "relevant core tools"
    role_blob = f"{opp.get('title', '')} {opp.get('description', '')}".lower()
    matched = [s for s in skills if s.lower() in role_blob]
    rest = [s for s in skills if s not in matched]
    return ", ".join((matched + rest)[:8])


def _render_template(template: str, ctx: dict) -> str:
    out = template
    for k, v in ctx.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def generate_application_packet(profile: dict, opp: dict) -> dict:
    """Dynamically builds tailored hook, compelling cold email, and motivation letter from live profile."""
    name = (profile.get("full_name") or "").strip() or "[Your Name]"
    college = (profile.get("college") or "").strip() or "[Your University]"
    degree_year = (profile.get("degree_year") or "").strip() or "Undergraduate Student"
    email = (profile.get("email") or "").strip() or "[Your Email]"

    title = opp.get("title") or "Intern"
    org = opp.get("organization") or "Your Team"
    domain = opp.get("domain") or profile.get("primary_domain") or "tech"
    voice = _DOMAIN_VOICE.get(domain, _DOMAIN_VOICE["tech"])
    domain_label = DOMAINS.get(domain, DOMAINS["tech"])["label"]

    skills = _safe_list(profile.get("skills_json") or profile.get("skills"))
    skills_str = _pick_relevant_skills(skills, opp)

    highlights = _pick_relevant_highlights(
        _safe_list(profile.get("highlights_json") or profile.get("highlights")),
        opp,
    )
    compact_proofs = [_compact_hook_phrase(h) for h in highlights[:3]]
    if len(compact_proofs) >= 3:
        proof_line = f"{compact_proofs[0]}, {compact_proofs[1]}, and {compact_proofs[2]}"
    elif len(compact_proofs) == 2:
        proof_line = f"{compact_proofs[0]} and {compact_proofs[1]}"
    else:
        proof_line = compact_proofs[0]

    highlights_bullets = "\n".join(f"• {h}" for h in highlights)
    links_block = _format_links(profile)
    ask_line = voice["ask"].replace("{company}", org)

    ctx = {
        "name": name,
        "college": college,
        "degree_year": degree_year,
        "email": email,
        "role": title,
        "company": org,
        "domain": domain_label,
        "skills": skills_str,
        "top_highlight": highlights[0],
        "highlights": highlights_bullets,
        "links": links_block,
    }

    custom_pitch = (profile.get("custom_pitch_template") or "").strip()
    if custom_pitch:
        hook_pitch = _render_template(custom_pitch, ctx)
    else:
        hook_pitch = (
            f"I'm {name}, a {degree_year} student at {college} who {voice['identity']} — notably {proof_line}. "
            f"For {org}'s {title} role, I bring hands-on experience in {skills_str} along with {voice['value_prop']}."
        )

    custom_email = (profile.get("custom_email_template") or "").strip()
    if custom_email:
        cold_email = _render_template(custom_email, ctx)
    else:
        subject = f"Application for {title} — {name}"
        cold_email = (
            f"Subject: {subject}\n\n"
            f"Hi {org} Team,\n\n"
            f"I'm {name} ({degree_year}, {college}), reaching out regarding the {title} opening at {org}. "
            f"I'm a builder who learns by taking real products and workflows to production — here is a quick snapshot of what I've shipped:\n\n"
            f"{highlights_bullets}\n\n"
            f"Core Stack & Skills: {skills_str}\n\n"
            f"Live Work & Links:\n"
            f"{links_block}\n\n"
            f"I would bring {voice['value_prop']} to {org}. {ask_line}\n\n"
            f"Best regards,\n"
            f"{name}\n"
            f"{degree_year} • {college}\n"
            f"{email}"
        )

    motivation_letter = (
        f"Dear {org} Selection Committee,\n\n"
        f"I am applying for the {title} opportunity ({domain_label}) at {org}. As a {degree_year} student at {college}, "
        f"I have consistently focused on shipping tangible, verified work beyond coursework.\n\n"
        f"Selected Highlights & Proof of Work:\n"
        f"{highlights_bullets}\n\n"
        f"With practical depth in {skills_str}, I am eager to bring {voice['value_prop']} to {org} and contribute meaningfully from week one.\n\n"
        f"Portfolio & Links:\n{links_block}\n\n"
        f"Thank you for your time and consideration.\n\n"
        f"Sincerely,\n"
        f"{name}\n"
        f"{email}"
    )

    return {
        "hook_pitch": hook_pitch,
        "cold_email": cold_email,
        "motivation_letter": motivation_letter,
        "subject": f"Application for {title} — {name}",
    }

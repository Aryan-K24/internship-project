"""Zero-cost auto-reflecting multi-domain cold email, hook, and motivation letter engine."""

import json
from core.constants import DOMAINS

_DOMAIN_VOICE = {
    "tech": {
        "opener": "I build and ship practical software beyond coursework",
        "value_prop": "fast full-stack execution, clean engineering, and user-first product thinking",
    },
    "research": {
        "opener": "I am eager to contribute to rigorous research and experimental problem-solving",
        "value_prop": "careful analytical methodology, reproducible implementation, and deep curiosity",
    },
    "commerce": {
        "opener": "I focus on structured financial analysis, market research, and business execution",
        "value_prop": "spreadsheet modeling rigor, commercial awareness, and sharp analytical clarity",
    },
    "content": {
        "opener": "I craft clear, engaging, research-backed writing tailored to real audiences",
        "value_prop": "strong editorial voice, SEO/research discipline, and reliable turnaround",
    },
    "media_design": {
        "opener": "I turn concepts into high-retention visual stories and intuitive user experiences",
        "value_prop": "visual pacing, design sensibility, and audience-focused creative execution",
    },
    "core_eng": {
        "opener": "I enjoy bridging engineering fundamentals with hands-on prototyping and lab work",
        "value_prop": "systematic troubleshooting, CAD/hardware discipline, and practical build reliability",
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
        links.append(f"- Featured Work / Portfolio Sample: {profile['work_sample_url']}")
    if profile.get("portfolio_url"):
        links.append(f"- Portfolio Website: {profile['portfolio_url']}")
    if profile.get("github_url"):
        links.append(f"- GitHub: {profile['github_url']}")
    if profile.get("linkedin_url"):
        links.append(f"- LinkedIn: {profile['linkedin_url']}")
    return "\n".join(links) if links else "- Links available on request (add yours in Profile & CV Studio)"


def _pick_relevant_highlights(highlights: list[str], opp: dict) -> list[str]:
    if not highlights:
        return [
            "Hands-on project & practical coursework delivery with measurable outcomes",
            "Self-driven execution, fast iteration, and clear documentation",
        ]
    role_words = set((f"{opp.get('title', '')} {opp.get('description', '')}").lower().split())
    scored = sorted(
        highlights,
        key=lambda h: sum(1 for w in role_words if len(w) >= 4 and w in h.lower()),
        reverse=True,
    )
    return scored[:3]


def _render_template(template: str, ctx: dict) -> str:
    out = template
    for k, v in ctx.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def generate_application_packet(profile: dict, opp: dict) -> dict:
    """Dynamically builds tailored hook, cold email, and motivation letter from user's live profile."""
    name = (profile.get("full_name") or "").strip() or "[Your Name]"
    college = (profile.get("college") or "").strip() or "[Your College / University]"
    degree_year = (profile.get("degree_year") or "").strip() or "Undergraduate Student"
    email = (profile.get("email") or "").strip() or "[Your Email]"

    title = opp.get("title") or "Intern"
    org = opp.get("organization") or "Your Team"
    domain = opp.get("domain") or profile.get("primary_domain") or "tech"
    voice = _DOMAIN_VOICE.get(domain, _DOMAIN_VOICE["tech"])
    domain_label = DOMAINS.get(domain, DOMAINS["tech"])["label"]

    skills = _safe_list(profile.get("skills_json") or profile.get("skills"))
    skills_str = ", ".join(skills[:8]) if skills else "relevant core tools and fundamentals"

    highlights = _pick_relevant_highlights(
        _safe_list(profile.get("highlights_json") or profile.get("highlights")),
        opp,
    )
    top_highlight = highlights[0]
    highlights_bullets = "\n".join(f"• {h}" for h in highlights)
    links_block = _format_links(profile)

    ctx = {
        "name": name,
        "college": college,
        "degree_year": degree_year,
        "email": email,
        "role": title,
        "company": org,
        "domain": domain_label,
        "skills": skills_str,
        "top_highlight": top_highlight,
        "highlights": highlights_bullets,
        "links": links_block,
    }

    custom_pitch = (profile.get("custom_pitch_template") or "").strip()
    if custom_pitch:
        hook_pitch = _render_template(custom_pitch, ctx)
    else:
        hook_pitch = (
            f"I am a {degree_year} at {college}, and {voice['opener']} — most notably: {top_highlight}. "
            f"I would bring to {org}'s {title} role {voice['value_prop']}, backed by hands-on work with {skills_str}."
        )

    custom_email = (profile.get("custom_email_template") or "").strip()
    if custom_email:
        cold_email = _render_template(custom_email, ctx)
    else:
        cold_email = (
            f"Subject: Application for {title} — {name}\n\n"
            f"Dear {org} Hiring Team,\n\n"
            f"I am {name}, a {degree_year} at {college}. I am writing to express strong interest in the {title} opportunity at {org}.\n\n"
            f"{voice['opener'].capitalize()}. My key work highlights include:\n"
            f"{highlights_bullets}\n\n"
            f"Core Skills & Tools: {skills_str}\n\n"
            f"Work Samples & Links:\n"
            f"{links_block}\n\n"
            f"I would love the chance to bring {voice['value_prop']} to {org}. Thank you for your time and consideration.\n\n"
            f"Warm regards,\n"
            f"{name}\n"
            f"{degree_year} | {college}\n"
            f"{email}"
        )

    motivation_letter = (
        f"Dear {org} Selection Committee,\n\n"
        f"I am pleased to apply for the {title} position ({domain_label}) at {org}. Currently pursuing {degree_year} at {college}, "
        f"I have consistently focused on translating classroom concepts into concrete, real-world work.\n\n"
        f"Specifically, my recent work demonstrates my readiness for this opportunity:\n"
        f"{highlights_bullets}\n\n"
        f"With practical grounding in {skills_str}, I am excited to contribute {voice['value_prop']} to {org}'s ongoing initiatives "
        f"while learning from your team.\n\n"
        f"Portfolio & Links:\n{links_block}\n\n"
        f"Thank you for reviewing my application.\n\n"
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

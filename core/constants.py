"""Shared domain taxonomy, anti-spam rules, and search aliases."""

DOMAINS = {
    "tech": {
        "slug": "tech",
        "label": "Tech, AI & Software",
        "short": "Tech & AI",
        "icon": "fa-code",
        "color": "indigo",
        "sample_proof_label": "GitHub / Live App / Play Store Link",
        "sample_skills": ["Python", "React", "Next.js", "TypeScript", "SQL", "FastAPI", "AI/ML", "Firebase"],
    },
    "research": {
        "slug": "research",
        "label": "Research & Fellowships",
        "short": "Research",
        "icon": "fa-microscope",
        "color": "teal",
        "sample_proof_label": "Research Paper / Lab / Google Scholar Link",
        "sample_skills": ["Literature Review", "Data Analysis", "Python/R", "Experimental Design", "LaTeX", "Simulation"],
    },
    "commerce": {
        "slug": "commerce",
        "label": "Commerce, Finance & Policy",
        "short": "Commerce & Finance",
        "icon": "fa-chart-line",
        "color": "emerald",
        "sample_proof_label": "Financial Model / Case Deck / LinkedIn Article",
        "sample_skills": ["Financial Modeling", "Excel", "Valuation", "Accounting", "Equity Research", "Policy Analysis"],
    },
    "content": {
        "slug": "content",
        "label": "Content Writing & Media",
        "short": "Content & Writing",
        "icon": "fa-pen-nib",
        "color": "amber",
        "sample_proof_label": "Medium / Blog / Published Articles Link",
        "sample_skills": ["SEO Writing", "Copywriting", "Editorial Research", "Storytelling", "WordPress", "Newsletter"],
    },
    "media_design": {
        "slug": "media_design",
        "label": "Filmmaking, Video & Design",
        "short": "Film & Design",
        "icon": "fa-film",
        "color": "rose",
        "sample_proof_label": "Showreel / YouTube / Behance / Figma Portfolio",
        "sample_skills": ["Premiere Pro", "DaVinci Resolve", "After Effects", "Cinematography", "Figma", "UI/UX"],
    },
    "core_eng": {
        "slug": "core_eng",
        "label": "Core Engineering & Science",
        "short": "Core Eng & Bio",
        "icon": "fa-gears",
        "color": "sky",
        "sample_proof_label": "CAD / Hardware / Lab Portfolio Link",
        "sample_skills": ["AutoCAD", "SolidWorks", "MATLAB", "Embedded C", "PCB Design", "Wet Lab / Biotech"],
    },
}

SPAM_PATTERNS = [
    "registration fee",
    "training fee",
    "pay to intern",
    "payable by intern",
    "security deposit",
    "buy our course",
    "course fee",
    "unpaid",
    "no stipend",
    "voluntary unpaid",
    "commission only",
    "performance based only",
    "certificate only",
]

# Terms requiring strict whole-word boundary matching in both search & classification
WHOLE_WORD_TERMS = {
    "ai", "ml", "dl", "cv", "ar", "vr", "ui", "ux", "qa", "hr", "pr",
    "go", "r", "c", "c++", "c#", "js", "ts", "db", "sql", "api", "llm",
    "nlp", "rag", "aws", "gcp", "php", "ios", "java", "node", "rust",
    "ruby", "git", "css", "html", "vue", "sde", "swe", "ca", "cfa",
    "seo", "vfx", "cad", "pcb", "ev", "bio", "tax", "ib", "vc", "pe",
}

SEARCH_ALIASES = {
    "bengaluru": ["bangalore", "bengaluru"],
    "bangalore": ["bangalore", "bengaluru"],
    "nextjs": ["nextjs", "next.js"],
    "next.js": ["nextjs", "next.js"],
    "reactjs": ["reactjs", "react.js", "react"],
    "react.js": ["reactjs", "react.js", "react"],
    "nodejs": ["nodejs", "node.js", "node"],
    "node.js": ["nodejs", "node.js", "node"],
    "video": ["video", "filmmaking", "videography", "cinematography"],
    "filmmaking": ["filmmaking", "video", "videography", "cinematography", "film"],
    "commerce": ["commerce", "finance", "accounting", "audit", "tax", "equity"],
    "writing": ["writing", "content", "copywriting", "editorial", "journalism"],
}

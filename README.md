# Multi-Domain Opportunity & CV Cold-Email Platform

A 100% free, multi-domain student opportunity aggregator covering **Tech, Research Institutes (India & Global), Commerce/Finance, Content Writing, Filmmaking/Design, and Core Engineering** — paired with a zero-cost deterministic PDF CV extractor and auto-reflecting cold-email studio.

## Core Architecture
- `core/` — Database layer (SQLite locally, PostgreSQL-ready), 6-domain classifier & anti-spam filter, zero-API-cost PDF CV parser, and auto-reflecting cold-email/pitch generator.
- `sources/` — Plugin scraper registry across official public ATS APIs (Greenhouse, Lever, Ashby), remote RSS/JSON boards (Remotive, RemoteOK, WWR), India portals (Unstop, Internshala), creative/writing boards, and India + Global research & policy institutes.
- `templates/` & `app.py` — FastAPI server-rendered SEO directory, student CV Studio, private per-user tracker (`Pending Review → Applied → Rejected`), and sponsor/partner page.

## Local Quickstart
```bash
pip install -r requirements.txt
python app.py
```
Open `http://localhost:8000` in your browser.

"""Creative, content writing, journalism, filmmaking, and design feeds."""

import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from sources.base import fetch_text, clean_html, is_early_career_title


def fetch_creative_and_writing() -> list[dict]:
    results = []

    # 1. ProBlogger RSS (Global Paid Content Writing & Editorial)
    pb_xml = fetch_text("https://problogger.com/jobs/feed/", timeout=10)
    if pb_xml:
        try:
            root = ET.fromstring(pb_xml)
            for item in root.findall("./channel/item")[:12]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                desc = clean_html(item.findtext("description") or "")
                results.append({
                    "title": title,
                    "organization": "ProBlogger Verified Client",
                    "domain": "content",
                    "opp_type": "Industry",
                    "location": "Remote (Global)",
                    "region": "Global",
                    "is_remote": 1,
                    "stipend": "Paid Freelance / Internship",
                    "eligibility": "Global Writers",
                    "url": link,
                    "source": "ProBlogger",
                    "description": desc or f"Paid writing / editorial role: {title}.",
                })
        except Exception:
            pass

    # 2. Dribbble Jobs (Design, Motion, UI/UX)
    dr_html = fetch_text("https://dribbble.com/jobs", timeout=10)
    if dr_html:
        try:
            soup = BeautifulSoup(dr_html, "html.parser")
            for li in soup.select("li.job-listing, .job-board-listing")[:15]:
                a = li.select_one("a[href*='/jobs/']")
                title_el = li.select_one(".job-title, h4, h3")
                comp_el = li.select_one(".company-name, .job-company")
                if not a or not title_el:
                    continue
                title = title_el.get_text(strip=True)
                if not (is_early_career_title(title) or "design" in title.lower() or "video" in title.lower()):
                    continue
                href = a.get("href", "")
                job_url = f"https://dribbble.com{href}" if href.startswith("/") else href
                results.append({
                    "title": title,
                    "organization": comp_el.get_text(strip=True) if comp_el else "Design Studio",
                    "domain": "media_design",
                    "opp_type": "Industry",
                    "location": "Remote / Global",
                    "region": "Global",
                    "is_remote": 1,
                    "stipend": "Competitive Paid",
                    "url": job_url,
                    "source": "Dribbble Jobs",
                    "description": f"Design / visual creative role: {title}.",
                })
        except Exception:
            pass

    # 3. Verified Curated Creative, Filmmaking & Editorial Portals (India + Global)
    curated_creative = [
        {
            "title": "UI/UX & Product Design Internships Directory",
            "organization": "Behance Creative Careers",
            "domain": "media_design",
            "opp_type": "Industry",
            "location": "India & Global (Remote / Hybrid)",
            "region": "Global",
            "is_remote": 1,
            "stipend": "Paid Creative Stipend",
            "eligibility": "Design, Motion & Filmmaking Portfolios",
            "url": "https://www.behance.net/joblist?field=graphic%20design&type=internship",
            "source": "Behance Jobs",
            "description": "Direct internship board across UI/UX, Motion Graphics, Cinematography, and Creative Direction.",
        },
        {
            "title": "Film, Video Editing & Production Internships",
            "organization": "Stage 32 & Mandy Production Network",
            "domain": "media_design",
            "opp_type": "Industry",
            "location": "Global & Remote Post-Production",
            "region": "Global",
            "is_remote": 1,
            "stipend": "Paid Production / Post Stipend",
            "eligibility": "Filmmaking, Premiere/DaVinci, Showreel Required",
            "url": "https://www.mandy.com/jobs",
            "source": "Mandy Network",
            "description": "Verified film, cinematography, assistant director, and video post-production opportunities worldwide.",
        },
        {
            "title": "Journalism, Editorial & Media Internships",
            "organization": "JournalismJobs Portal",
            "domain": "content",
            "opp_type": "Industry",
            "location": "Global / Remote",
            "region": "Global",
            "is_remote": 1,
            "stipend": "Paid Editorial Stipend",
            "eligibility": "Writing Samples / Published Clips",
            "url": "https://www.journalismjobs.com/job-listings?internships=1",
            "source": "JournalismJobs",
            "description": "Verified editorial, journalism, podcast scriptwriting, and digital publishing internships.",
        },
    ]
    results.extend(curated_creative)
    return results

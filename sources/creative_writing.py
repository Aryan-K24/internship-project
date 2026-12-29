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
        {
            "title": "Dow Jones News Fund Paid Journalism Internships",
            "organization": "Dow Jones News Fund",
            "domain": "content",
            "opp_type": "Fellowship",
            "location": "Global Newsrooms & Digital Desks",
            "region": "Global",
            "is_remote": 0,
            "stipend": "$450+/week Paid Newsroom Salary + $1,500 Scholarship",
            "eligibility": "College Students in Journalism, Writing, Data & Multiplatform Editing",
            "url": "https://www.dowjonesnewsfund.org/programs/",
            "source": "Dow Jones News Fund",
            "description": "Paid summer editorial fellowships in business reporting, data journalism, multiplatform editing, and digital media.",
        },
        {
            "title": "AAAS Mass Media Science & Engineering Fellows",
            "organization": "AAAS (American Association for the Advancement of Science)",
            "domain": "content",
            "opp_type": "Fellowship",
            "location": "Major Media Outlets (Wired, NPR, Scientific American)",
            "region": "Global",
            "is_remote": 0,
            "stipend": "$10,000 Stipend + Travel Expenses",
            "eligibility": "STEM & Science Communication Students / Writers",
            "url": "https://www.aaas.org/programs/mass-media-fellowship",
            "source": "AAAS Official",
            "description": "10-week paid science journalism fellowship placing strong writers inside top media newsrooms.",
        },
        {
            "title": "Google Season of Docs — Technical Writing Stipend",
            "organization": "Google Open Source",
            "domain": "content",
            "opp_type": "Fellowship",
            "location": "Remote Worldwide",
            "region": "Global",
            "is_remote": 1,
            "stipend": "$3,000 – $6,000 Paid Writing Grant",
            "eligibility": "Technical Writers, Documentation Creators & Open Source Contributors",
            "url": "https://developers.google.com/season-of-docs",
            "source": "Google Season of Docs",
            "description": "Paid remote technical writing & documentation fellowships with leading open-source organizations.",
        },
        {
            "title": "The Hindu & Frontline Editorial Internship Track",
            "organization": "The Hindu Group",
            "domain": "content",
            "opp_type": "Industry",
            "location": "Chennai / New Delhi / Bengaluru / Mumbai",
            "region": "India",
            "is_remote": 0,
            "stipend": "Paid Newsroom / Editorial Stipend",
            "eligibility": "Journalism, English, Mass Comm & Humanities Students",
            "url": "https://www.thehindu.com/careers/",
            "source": "The Hindu Careers",
            "description": "Editorial, investigative reporting, copy desk, and multimedia feature writing opportunities in India.",
        },
        {
            "title": "Satyajit Ray Film & Television Institute (SRFTI) Production Fellowships",
            "organization": "SRFTI Kolkata",
            "domain": "media_design",
            "opp_type": "Fellowship",
            "location": "Kolkata, India",
            "region": "India",
            "is_remote": 0,
            "stipend": "Institute Production & Residency Support",
            "eligibility": "Cinematography, Direction, Sound & Film Editing Portfolios",
            "url": "https://srfti.ac.in/",
            "source": "SRFTI India",
            "description": "National cinema institute fellowships, workshops, and crew assistantships in filmmaking and editing.",
        },
        {
            "title": "Pixar / Disney Animation & Storytelling Internships",
            "organization": "Pixar Animation Studios",
            "domain": "media_design",
            "opp_type": "Industry",
            "location": "Emeryville, CA / Remote Hybrid",
            "region": "Global",
            "is_remote": 0,
            "stipend": "Paid Studio Internship Salary",
            "eligibility": "Animation, Storyboarding, 3D Art, Look Dev & Production Tech",
            "url": "https://www.pixar.com/internships",
            "source": "Pixar Careers",
            "description": "12-week paid studio internships in 3D animation, storyboarding, editorial, and creative pipeline tools.",
        },
        {
            "title": "Adobe Creative & Product Design Internships",
            "organization": "Adobe Design",
            "domain": "media_design",
            "opp_type": "Industry",
            "location": "Noida / Bengaluru / San Jose (Hybrid)",
            "region": "India",
            "is_remote": 0,
            "stipend": "₹60,000 – ₹1,00,000/month Internship Stipend",
            "eligibility": "UI/UX, Visual Design, Motion & Prototyping Portfolios",
            "url": "https://careers.adobe.com/us/en/students",
            "source": "Adobe Careers",
            "description": "High-impact product design, motion design, and creative cloud UX internships in India and globally.",
        },
    ]
    results.extend(curated_creative)
    return results

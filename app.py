"""FastAPI web server for OpportunityAtlas — Multi-Domain Free Internship & CV Platform."""

import hashlib
import hmac
import os
from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from core.constants import DOMAINS
from core.cv_parser import extract_text_from_pdf_bytes, parse_cv_text
from core.database import (
    authenticate_user,
    create_user,
    get_connection,
    get_opportunity_by_id,
    get_platform_stats,
    get_user_profile,
    init_db,
    list_opportunities,
    save_user_profile,
    set_user_application_status,
)
from core.draft_engine import generate_application_packet
from sources.runner import run_all_sources

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SECRET_KEY = os.environ.get("APP_SECRET_KEY", "local-dev-secret-change-in-prod")
COOKIE_NAME = "oa_session"

app = FastAPI(title="OpportunityAtlas")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def _sign_uid(uid: int) -> str:
    sig = hmac.new(SECRET_KEY.encode("utf-8"), str(uid).encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{uid}.{sig}"


def _read_uid(cookie_val: str | None) -> int:
    if not cookie_val or "." not in cookie_val:
        return 1
    try:
        uid_str, sig = cookie_val.split(".", 1)
        uid = int(uid_str)
        expected = _sign_uid(uid).split(".", 1)[1]
        return uid if hmac.compare_digest(sig, expected) else 1
    except Exception:
        return 1


def _get_current_user(request: Request) -> dict:
    uid = _read_uid(request.cookies.get(COOKIE_NAME))
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, email, full_name FROM users WHERE id = ?", (uid,))
    row = cur.fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"id": 1, "email": "demo@student.local", "full_name": "Demo Student"}


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def page_explore(request: Request):
    user = _get_current_user(request)
    stats = get_platform_stats(user["id"])
    return templates.TemplateResponse(
        request,
        "index.html",
        {"active_page": "explore", "current_user": user, "domains": DOMAINS, "stats": stats},
    )


@app.get("/role/{opp_id}", response_class=HTMLResponse)
def page_role_detail(request: Request, opp_id: int):
    user = _get_current_user(request)
    opp = get_opportunity_by_id(opp_id, user["id"])
    if not opp:
        return HTMLResponse("Opportunity not found", status_code=404)
    profile = get_user_profile(user["id"])
    packet = generate_application_packet(profile, opp)
    return templates.TemplateResponse(
        request,
        "role_detail.html",
        {"active_page": "explore", "current_user": user, "opp": opp, "packet": packet},
    )


@app.get("/profile", response_class=HTMLResponse)
def page_profile(request: Request, saved: str = ""):
    user = _get_current_user(request)
    profile = get_user_profile(user["id"])
    sample_opp = {
        "title": "Summer Intern / Fellow",
        "organization": "Example Organization",
        "domain": profile.get("primary_domain") or "tech",
        "description": "",
    }
    preview = generate_application_packet(profile, sample_opp)
    msg = ""
    if saved == "cv":
        msg = "CV PDF parsed at ₹0 cost and saved! Your cold emails everywhere now reflect your updated CV."
    elif saved == "profile":
        msg = "Profile saved! All cold emails and pitches across the platform updated automatically."
    return templates.TemplateResponse(
        request,
        "profile.html",
        {
            "active_page": "profile",
            "current_user": user,
            "profile": profile,
            "domains": DOMAINS,
            "preview": preview,
            "message": msg,
        },
    )


@app.post("/profile/upload-cv")
async def upload_cv(request: Request, cv_file: UploadFile = File(...)):
    user = _get_current_user(request)
    pdf_bytes = await cv_file.read()
    text = extract_text_from_pdf_bytes(pdf_bytes)
    existing = get_user_profile(user["id"])
    if text:
        parsed = parse_cv_text(text)
        merged = {
            "full_name": parsed.get("full_name") or existing.get("full_name") or user["full_name"],
            "email": parsed.get("email") or existing.get("email") or user["email"],
            "college": parsed.get("college") or existing.get("college"),
            "degree_year": parsed.get("degree_year") or existing.get("degree_year"),
            "primary_domain": parsed.get("primary_domain") or existing.get("primary_domain", "tech"),
            "bio_tagline": parsed.get("bio_tagline") or existing.get("bio_tagline"),
            "portfolio_url": parsed.get("portfolio_url") or existing.get("portfolio_url"),
            "github_url": parsed.get("github_url") or existing.get("github_url"),
            "linkedin_url": parsed.get("linkedin_url") or existing.get("linkedin_url"),
            "work_sample_url": parsed.get("work_sample_url") or existing.get("work_sample_url"),
            "skills": parsed.get("skills") or existing.get("skills", []),
            "highlights": parsed.get("highlights") or existing.get("highlights", []),
            "custom_pitch_template": existing.get("custom_pitch_template", ""),
            "custom_email_template": existing.get("custom_email_template", ""),
            "cv_filename": cv_file.filename or "uploaded_cv.pdf",
        }
        save_user_profile(user["id"], merged)
    return RedirectResponse("/profile?saved=cv", status_code=303)


@app.post("/profile/save")
def save_profile_form(
    request: Request,
    full_name: str = Form(""),
    email: str = Form(""),
    college: str = Form(""),
    degree_year: str = Form(""),
    primary_domain: str = Form("tech"),
    portfolio_url: str = Form(""),
    github_url: str = Form(""),
    linkedin_url: str = Form(""),
    work_sample_url: str = Form(""),
    skills: str = Form(""),
    highlights: str = Form(""),
    custom_pitch_template: str = Form(""),
    custom_email_template: str = Form(""),
):
    user = _get_current_user(request)
    existing = get_user_profile(user["id"])
    save_user_profile(
        user["id"],
        {
            "full_name": full_name,
            "email": email,
            "college": college,
            "degree_year": degree_year,
            "primary_domain": primary_domain,
            "bio_tagline": existing.get("bio_tagline", ""),
            "portfolio_url": portfolio_url,
            "github_url": github_url,
            "linkedin_url": linkedin_url,
            "work_sample_url": work_sample_url,
            "skills": skills,
            "highlights": highlights,
            "custom_pitch_template": custom_pitch_template,
            "custom_email_template": custom_email_template,
            "cv_filename": existing.get("cv_filename", ""),
        },
    )
    return RedirectResponse("/profile?saved=profile", status_code=303)


@app.get("/tracker", response_class=HTMLResponse)
def page_tracker(request: Request):
    user = _get_current_user(request)
    stats = get_platform_stats(user["id"])
    return templates.TemplateResponse(
        request,
        "tracker.html",
        {"active_page": "tracker", "current_user": user, "stats": stats},
    )


@app.get("/sponsor", response_class=HTMLResponse)
def page_sponsor(request: Request):
    user = _get_current_user(request)
    return templates.TemplateResponse(
        request,
        "sponsor.html",
        {"active_page": "sponsor", "current_user": user},
    )


@app.post("/auth/register")
def auth_register(full_name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    ok, res = create_user(email=email, full_name=full_name, password=password)
    if not ok:
        return HTMLResponse(f"<p>{res} <a href='/'>Go back</a></p>", status_code=400)
    resp = RedirectResponse("/profile", status_code=303)
    resp.set_cookie(COOKIE_NAME, _sign_uid(int(res)), httponly=True, samesite="lax")
    return resp


@app.post("/auth/login")
def auth_login(email: str = Form(...), password: str = Form(...)):
    user = authenticate_user(email, password)
    if not user:
        return HTMLResponse("<p>Invalid email or password. <a href='/'>Go back</a></p>", status_code=401)
    resp = RedirectResponse("/", status_code=303)
    resp.set_cookie(COOKIE_NAME, _sign_uid(user["id"]), httponly=True, samesite="lax")
    return resp


@app.get("/auth/logout")
def auth_logout():
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(COOKIE_NAME)
    return resp


# ---- JSON APIs ----

@app.get("/api/opportunities")
def api_opportunities(
    request: Request,
    domain: str = "all",
    region: str = "all",
    opp_type: str = "all",
    search: str = "",
    sort: str = "newest",
    tracker_filter: str = "feed",
    limit: int = 300,
):
    user = _get_current_user(request)
    opps = list_opportunities(
        domain=domain,
        region=region,
        opp_type=opp_type,
        search=search,
        sort=sort,
        user_id=user["id"],
        tracker_filter=tracker_filter,
        limit=limit,
    )
    stats = get_platform_stats(user["id"])
    return JSONResponse({"opportunities": opps, "stats": stats})


@app.get("/api/opportunities/{opp_id}/packet")
def api_opportunity_packet(request: Request, opp_id: int):
    user = _get_current_user(request)
    opp = get_opportunity_by_id(opp_id, user["id"])
    if not opp:
        return JSONResponse({"error": "Not found"}, status_code=404)
    profile = get_user_profile(user["id"])
    packet = generate_application_packet(profile, opp)
    return JSONResponse({"opportunity": opp, "packet": packet})


@app.get("/api/profile/preview")
def api_profile_preview(request: Request, domain: str = "tech"):
    user = _get_current_user(request)
    profile = get_user_profile(user["id"])
    sample_opp = {
        "title": f"{DOMAINS.get(domain, DOMAINS['tech'])['short']} Intern",
        "organization": "Example Organization",
        "domain": domain,
        "description": "",
    }
    return JSONResponse(generate_application_packet(profile, sample_opp))


@app.post("/api/tracker/status")
async def api_tracker_status(request: Request):
    user = _get_current_user(request)
    body = await request.json()
    opp_id = int(body.get("opportunity_id"))
    status = body.get("status", "Pending Review")
    set_user_application_status(user["id"], opp_id, status)
    return JSONResponse({"status": "ok", "stats": get_platform_stats(user["id"])})


@app.post("/api/scout/trigger")
def api_scout_trigger():
    summary = run_all_sources()
    return JSONResponse(summary)


if __name__ == "__main__":
    import uvicorn
    init_db()
    if get_platform_stats()["total_active"] == 0:
        print("[Boot] Seeding initial multi-domain opportunities...")
        run_all_sources()
    uvicorn.run(app, host="0.0.0.0", port=8000)

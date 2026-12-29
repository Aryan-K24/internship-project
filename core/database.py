"""Dual-backend database layer: SQLite (local prototype) + PostgreSQL (production via DATABASE_URL)."""

import hashlib
import hmac
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta
from core.constants import DOMAINS, SEARCH_ALIASES, WHOLE_WORD_TERMS

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "platform.db")


class _CompatRow(dict):
    """Row mapping supporting both dict key lookup (`row['col']`) and tuple indexing (`row[0]`)."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class _CompatCursor:
    """Thin cursor adapter translating `?` placeholders to `%s` when connected to PostgreSQL."""

    def __init__(self, raw_cursor, is_pg: bool = False):
        self._cur = raw_cursor
        self._is_pg = is_pg

    def execute(self, sql: str, params=()):
        q = sql.replace("?", "%s") if self._is_pg else sql
        self._cur.execute(q, params or ())
        return self

    def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return _CompatRow(row) if self._is_pg and isinstance(row, dict) else row

    def fetchall(self):
        rows = self._cur.fetchall()
        if self._is_pg:
            return [_CompatRow(r) if isinstance(r, dict) else r for r in rows]
        return rows

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    @property
    def lastrowid(self):
        return getattr(self._cur, "lastrowid", None)


class _CompatConnection:
    def __init__(self, raw_conn, is_pg: bool = False):
        self._conn = raw_conn
        self.is_pg = is_pg

    def cursor(self) -> _CompatCursor:
        return _CompatCursor(self._conn.cursor(), is_pg=self.is_pg)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def is_postgres() -> bool:
    url = os.environ.get("DATABASE_URL", "").strip()
    return url.startswith(("postgres://", "postgresql://"))


def get_db_path() -> str:
    if os.environ.get("VERCEL") == "1":
        return "/tmp/platform.db"
    return os.environ.get("LOCAL_DB_PATH", DEFAULT_DB_PATH)


def get_connection() -> _CompatConnection:
    if is_postgres():
        import psycopg
        from psycopg.rows import dict_row

        db_url = os.environ["DATABASE_URL"].strip()
        if db_url.startswith("postgres://"):
            db_url = "postgresql://" + db_url[len("postgres://"):]
        raw = psycopg.connect(db_url, row_factory=dict_row)
        return _CompatConnection(raw, is_pg=True)

    raw = sqlite3.connect(get_db_path())
    raw.row_factory = sqlite3.Row
    return _CompatConnection(raw, is_pg=False)


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000).hex()
    return f"{salt}${dk}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected = stored.split("$", 1)
        actual = hash_password(password, salt).split("$", 1)[1]
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    pk = "SERIAL PRIMARY KEY" if conn.is_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"

    cur.execute(f"""
    CREATE TABLE IF NOT EXISTS opportunities (
        id {pk},
        opp_key TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        organization TEXT NOT NULL,
        domain TEXT NOT NULL DEFAULT 'tech',
        opp_type TEXT NOT NULL DEFAULT 'Industry',
        location TEXT DEFAULT 'Remote / Flexible',
        region TEXT NOT NULL DEFAULT 'India',
        is_remote INTEGER DEFAULT 0,
        stipend TEXT DEFAULT 'Paid',
        eligibility TEXT DEFAULT 'Open to Undergraduate / Graduate Students',
        deadline TEXT DEFAULT '',
        url TEXT NOT NULL,
        source TEXT NOT NULL,
        description TEXT DEFAULT '',
        status TEXT DEFAULT 'Active',
        is_verified INTEGER DEFAULT 1,
        is_featured INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        last_checked_at TEXT
    )
    """)

    cur.execute(f"""
    CREATE TABLE IF NOT EXISTS users (
        id {pk},
        email TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS user_profiles (
        user_id INTEGER PRIMARY KEY,
        full_name TEXT DEFAULT '',
        email TEXT DEFAULT '',
        college TEXT DEFAULT '',
        degree_year TEXT DEFAULT '',
        primary_domain TEXT DEFAULT 'tech',
        bio_tagline TEXT DEFAULT '',
        portfolio_url TEXT DEFAULT '',
        github_url TEXT DEFAULT '',
        linkedin_url TEXT DEFAULT '',
        work_sample_url TEXT DEFAULT '',
        skills_json TEXT DEFAULT '[]',
        highlights_json TEXT DEFAULT '[]',
        custom_pitch_template TEXT DEFAULT '',
        custom_email_template TEXT DEFAULT '',
        cv_filename TEXT DEFAULT '',
        updated_at TEXT NOT NULL
    )
    """)

    cur.execute(f"""
    CREATE TABLE IF NOT EXISTS user_applications (
        id {pk},
        user_id INTEGER NOT NULL,
        opportunity_id INTEGER NOT NULL,
        status TEXT NOT NULL,
        notes TEXT DEFAULT '',
        updated_at TEXT NOT NULL,
        UNIQUE(user_id, opportunity_id)
    )
    """)

    cur.execute(f"""
    CREATE TABLE IF NOT EXISTS scout_runs (
        id {pk},
        source_name TEXT NOT NULL,
        added_count INTEGER DEFAULT 0,
        updated_count INTEGER DEFAULT 0,
        skipped_spam INTEGER DEFAULT 0,
        status TEXT DEFAULT 'ok',
        ran_at TEXT NOT NULL
    )
    """)

    # Seed Demo Student User (id=1) so visitors can explore Profile/CV/Tracker immediately
    cur.execute("SELECT id FROM users WHERE id = 1")
    if not cur.fetchone():
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "INSERT INTO users (id, email, full_name, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (1, "demo@student.local", "Demo Student", hash_password("demo1234"), now),
        )
        if conn.is_pg:
            cur.execute("SELECT setval(pg_get_serial_sequence('users', 'id'), COALESCE((SELECT MAX(id) FROM users), 1))")
        cur.execute(
            """
            INSERT INTO user_profiles (
                user_id, full_name, email, college, degree_year, primary_domain,
                bio_tagline, portfolio_url, github_url, linkedin_url, work_sample_url,
                skills_json, highlights_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                "Demo Student",
                "demo@student.local",
                "Your University",
                "2nd Year Undergraduate",
                "tech",
                "Upload your CV PDF above to auto-fill your real projects, skills, and links!",
                "",
                "",
                "",
                "",
                json.dumps(["Python", "React", "Excel", "Content Writing", "Video Editing"]),
                json.dumps([
                    "Built & published a hands-on domain project with measurable results",
                    "Created practical portfolio samples ready for fast team onboarding",
                ]),
                now,
            ),
        )

    conn.commit()
    conn.close()


def make_opp_key(org: str, title: str, url: str) -> str:
    o = "".join(filter(str.isalnum, (org or "").lower()))[:32]
    t = "".join(filter(str.isalnum, (title or "").lower()))[:40]
    u = hashlib.md5((url or "").encode("utf-8")).hexdigest()[:10]
    return f"{o}_{t}_{u}"


def upsert_opportunity(opp: dict) -> str:
    """Inserts or updates an opportunity cleanly. Returns 'added' or 'updated'."""
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    key = opp.get("opp_key") or make_opp_key(opp["organization"], opp["title"], opp["url"])

    cur.execute("SELECT id FROM opportunities WHERE opp_key = ?", (key,))
    existing = cur.fetchone()
    if existing:
        cur.execute(
            """
            UPDATE opportunities
            SET title = ?, organization = ?, domain = ?, opp_type = ?, location = ?,
                region = ?, is_remote = ?, stipend = ?, eligibility = ?, deadline = ?,
                url = ?, source = ?, description = ?, status = ?, updated_at = ?, last_checked_at = ?
            WHERE id = ?
            """,
            (
                opp["title"], opp["organization"], opp["domain"], opp["opp_type"], opp["location"],
                opp["region"], opp["is_remote"], opp["stipend"], opp.get("eligibility", "Open to Students"),
                opp.get("deadline", ""), opp["url"], opp["source"], opp.get("description", ""),
                opp.get("status", "Active"), now, now, existing["id"],
            ),
        )
        conn.commit()
        conn.close()
        return "updated"

    cur.execute(
        """
        INSERT INTO opportunities (
            opp_key, title, organization, domain, opp_type, location, region, is_remote,
            stipend, eligibility, deadline, url, source, description, status,
            is_verified, is_featured, created_at, updated_at, last_checked_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            key, opp["title"], opp["organization"], opp["domain"], opp["opp_type"],
            opp["location"], opp["region"], opp["is_remote"], opp["stipend"],
            opp.get("eligibility", "Open to Students"), opp.get("deadline", ""),
            opp["url"], opp["source"], opp.get("description", ""), opp.get("status", "Active"),
            1, 1 if opp.get("is_featured") else 0, now, now, now,
        ),
    )
    conn.commit()
    conn.close()
    return "added"


def expire_old_opportunities() -> int:
    """Marks opportunities with YYYY-MM-DD deadlines in the past as Expired."""
    today = datetime.now().strftime("%Y-%m-%d")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE opportunities
        SET status = 'Expired', updated_at = ?
        WHERE status = 'Active' AND deadline != '' AND length(deadline) = 10 AND deadline < ?
        """,
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), today),
    )
    count = cur.rowcount
    conn.commit()
    conn.close()
    return count


def log_scout_run(source_name: str, added: int, updated: int, skipped: int, status: str = "ok"):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO scout_runs (source_name, added_count, updated_count, skipped_spam, status, ran_at) VALUES (?, ?, ?, ?, ?, ?)",
        (source_name, added, updated, skipped, status, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()


def _score_search(row: dict, query: str) -> tuple[bool, int]:
    q = (query or "").strip().lower()
    if not q:
        return True, 0
    tokens = [t for t in re.split(r"[\s,/]+", q) if t]
    if not tokens:
        return True, 0

    title = (row.get("title") or "").lower()
    org = (row.get("organization") or "").lower()
    loc = (row.get("location") or "").lower()
    region = (row.get("region") or "").lower()
    source = (row.get("source") or "").lower()
    domain_lbl = DOMAINS.get(row.get("domain", "tech"), {}).get("label", "").lower()
    stipend = (row.get("stipend") or "").lower()
    desc = (row.get("description") or "").lower()
    is_remote = bool(row.get("is_remote"))
    meta_loc = f"{loc} {region} {source} {domain_lbl}"

    total = 0
    for tok in tokens:
        variants = SEARCH_ALIASES.get(tok, [tok])
        best = 0
        for var in variants:
            esc = re.escape(var)
            whole_re = re.compile(rf"(?<![a-z0-9]){esc}(?![a-z0-9])")
            strict = len(var) <= 3 or var in WHOLE_WORD_TERMS
            pref_re = None if strict else re.compile(rf"(?<![a-z0-9]){esc}")

            sc = 0
            if whole_re.search(title):
                sc += 120
            elif pref_re and pref_re.search(title):
                sc += 60

            if whole_re.search(org):
                sc += 80
            elif pref_re and pref_re.search(org):
                sc += 45

            if whole_re.search(meta_loc):
                sc += 55
            elif pref_re and pref_re.search(meta_loc):
                sc += 35
            if var == "remote" and is_remote and sc == 0:
                sc += 45

            if whole_re.search(stipend):
                sc += 25
            if whole_re.search(desc):
                sc += 20
            elif pref_re and pref_re.search(desc):
                sc += 10

            if sc > best:
                best = sc
        if best == 0:
            return False, 0
        total += best

    if len(tokens) > 1 and q in title:
        total += 100
    return True, total


def list_opportunities(
    domain: str = "all",
    region: str = "all",
    opp_type: str = "all",
    search: str = "",
    sort: str = "newest",
    user_id: int | None = None,
    tracker_filter: str = "active",
    limit: int = 200,
) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()

    query = """
    SELECT o.*, ua.status AS user_status, ua.updated_at AS user_updated_at
    FROM opportunities o
    LEFT JOIN user_applications ua
      ON ua.opportunity_id = o.id AND ua.user_id = ?
    WHERE o.status = 'Active'
    """
    params: list = [user_id or 1]

    if domain and domain != "all":
        query += " AND o.domain = ?"
        params.append(domain)
    if region == "India":
        query += " AND o.region = 'India'"
    elif region == "Global":
        query += " AND o.region = 'Global'"
    elif region == "Remote":
        query += " AND o.is_remote = 1"

    if opp_type and opp_type != "all":
        query += " AND o.opp_type = ?"
        params.append(opp_type)

    if tracker_filter == "feed":
        query += " AND (ua.status IS NULL OR ua.status = 'Saved')"
    elif tracker_filter in {"Pending Review", "Applied", "Rejected", "Saved"}:
        query += " AND ua.status = ?"
        params.append(tracker_filter)

    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    # Add freshness badges (Added Today / Closing Soon)
    today = datetime.now().date()
    today_str = today.strftime("%Y-%m-%d")
    soon_str = (today + timedelta(days=7)).strftime("%Y-%m-%d")
    for r in rows:
        r["is_new"] = (r.get("created_at") or "").startswith(today_str)
        dl = r.get("deadline") or ""
        r["closing_soon"] = bool(dl and len(dl) == 10 and today_str <= dl <= soon_str)
        r["domain_meta"] = DOMAINS.get(r["domain"], DOMAINS["tech"])

    search_scores = {}
    if search and search.strip():
        filtered = []
        for r in rows:
            ok, sc = _score_search(r, search)
            if ok:
                search_scores[r["id"]] = sc
                filtered.append(r)
        rows = filtered

    if search_scores and sort == "newest":
        rows.sort(key=lambda r: (search_scores.get(r["id"], 0), r.get("is_featured", 0), r.get("created_at", "")), reverse=True)
    elif sort == "deadline":
        rows.sort(key=lambda r: (0 if r.get("deadline") else 1, r.get("deadline") or "9999-12-31", r.get("id", 0)))
    elif sort == "oldest":
        rows.sort(key=lambda r: (r.get("user_updated_at") or r.get("created_at") or "", r.get("id") or 0))
    else:
        # newest (default) — featured + recently acted/created
        rows.sort(
            key=lambda r: (
                r.get("is_featured", 0) if tracker_filter in ("active", "feed") else 0,
                r.get("user_updated_at") or r.get("created_at") or "",
                r.get("id") or 0,
            ),
            reverse=True,
        )

    return rows[:limit]


def get_opportunity_by_id(opp_id: int, user_id: int = 1) -> dict | None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT o.*, ua.status AS user_status
        FROM opportunities o
        LEFT JOIN user_applications ua ON ua.opportunity_id = o.id AND ua.user_id = ?
        WHERE o.id = ?
        """,
        (user_id, opp_id),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["domain_meta"] = DOMAINS.get(d["domain"], DOMAINS["tech"])
    return d


def get_platform_stats(user_id: int = 1) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE status = 'Active'")
    total_active = cur.fetchone()[0]

    cur.execute("SELECT domain, COUNT(*) AS c FROM opportunities WHERE status = 'Active' GROUP BY domain")
    domain_counts = {r["domain"]: r["c"] for r in cur.fetchall()}

    cur.execute("SELECT COUNT(DISTINCT source) FROM opportunities WHERE status = 'Active'")
    sources_count = cur.fetchone()[0]

    cur.execute("SELECT status, COUNT(*) AS c FROM user_applications WHERE user_id = ? GROUP BY status", (user_id,))
    user_counts = {r["status"]: r["c"] for r in cur.fetchall()}

    cur.execute("SELECT MAX(ran_at) FROM scout_runs")
    last_scout = cur.fetchone()[0] or "Never"
    conn.close()

    return {
        "total_active": total_active,
        "domain_counts": domain_counts,
        "sources_count": sources_count,
        "pending_review": user_counts.get("Pending Review", 0),
        "applied": user_counts.get("Applied", 0),
        "rejected": user_counts.get("Rejected", 0),
        "saved": user_counts.get("Saved", 0),
        "last_scout": last_scout,
    }


def get_user_profile(user_id: int = 1) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return {
            "user_id": user_id,
            "full_name": "Student",
            "email": "",
            "college": "",
            "degree_year": "",
            "primary_domain": "tech",
            "bio_tagline": "",
            "portfolio_url": "",
            "github_url": "",
            "linkedin_url": "",
            "work_sample_url": "",
            "skills": [],
            "highlights": [],
            "custom_pitch_template": "",
            "custom_email_template": "",
            "cv_filename": "",
        }
    d = dict(row)
    try:
        d["skills"] = json.loads(d.get("skills_json") or "[]")
    except Exception:
        d["skills"] = []
    try:
        d["highlights"] = json.loads(d.get("highlights_json") or "[]")
    except Exception:
        d["highlights"] = []
    return d


def save_user_profile(user_id: int, data: dict):
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    skills = data.get("skills", [])
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    highlights = data.get("highlights", [])
    if isinstance(highlights, str):
        highlights = [h.strip() for h in highlights.splitlines() if h.strip()]

    cur.execute(
        """
        INSERT INTO user_profiles (
            user_id, full_name, email, college, degree_year, primary_domain,
            bio_tagline, portfolio_url, github_url, linkedin_url, work_sample_url,
            skills_json, highlights_json, custom_pitch_template, custom_email_template,
            cv_filename, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            full_name = excluded.full_name,
            email = excluded.email,
            college = excluded.college,
            degree_year = excluded.degree_year,
            primary_domain = excluded.primary_domain,
            bio_tagline = excluded.bio_tagline,
            portfolio_url = excluded.portfolio_url,
            github_url = excluded.github_url,
            linkedin_url = excluded.linkedin_url,
            work_sample_url = excluded.work_sample_url,
            skills_json = excluded.skills_json,
            highlights_json = excluded.highlights_json,
            custom_pitch_template = excluded.custom_pitch_template,
            custom_email_template = excluded.custom_email_template,
            cv_filename = COALESCE(NULLIF(excluded.cv_filename, ''), user_profiles.cv_filename),
            updated_at = excluded.updated_at
        """,
        (
            user_id,
            data.get("full_name", "").strip(),
            data.get("email", "").strip(),
            data.get("college", "").strip(),
            data.get("degree_year", "").strip(),
            data.get("primary_domain", "tech"),
            data.get("bio_tagline", "").strip(),
            data.get("portfolio_url", "").strip(),
            data.get("github_url", "").strip(),
            data.get("linkedin_url", "").strip(),
            data.get("work_sample_url", "").strip(),
            json.dumps(skills),
            json.dumps(highlights),
            data.get("custom_pitch_template", ""),
            data.get("custom_email_template", ""),
            data.get("cv_filename", ""),
            now,
        ),
    )
    conn.commit()
    conn.close()


def set_user_application_status(user_id: int, opportunity_id: int, status: str):
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if status in {"Clear", "New", "Reset"}:
        cur.execute("DELETE FROM user_applications WHERE user_id = ? AND opportunity_id = ?", (user_id, opportunity_id))
    else:
        cur.execute(
            """
            INSERT INTO user_applications (user_id, opportunity_id, status, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, opportunity_id) DO UPDATE SET
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (user_id, opportunity_id, status, now),
        )
    conn.commit()
    conn.close()


def create_user(email: str, full_name: str, password: str) -> tuple[bool, int | str]:
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    email = email.strip().lower()
    try:
        if conn.is_pg:
            cur.execute(
                "INSERT INTO users (email, full_name, password_hash, created_at) VALUES (?, ?, ?, ?) RETURNING id",
                (email, full_name.strip(), hash_password(password), now),
            )
            uid = int(cur.fetchone()[0])
        else:
            cur.execute(
                "INSERT INTO users (email, full_name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (email, full_name.strip(), hash_password(password), now),
            )
            uid = cur.lastrowid
        cur.execute(
            "INSERT INTO user_profiles (user_id, full_name, email, updated_at) VALUES (?, ?, ?, ?)",
            (uid, full_name.strip(), email, now),
        )
        conn.commit()
        conn.close()
        return True, uid
    except Exception as exc:
        conn.close()
        err_l = str(exc).lower()
        if isinstance(exc, sqlite3.IntegrityError) or "unique" in err_l or "duplicate" in err_l:
            return False, "An account with this email already exists."
        raise


def list_active_role_ids(limit: int = 500) -> list[int]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM opportunities WHERE status = 'Active' ORDER BY id DESC LIMIT ?", (limit,))
    rows = [int(r["id"]) for r in cur.fetchall()]
    conn.close()
    return rows


def authenticate_user(email: str, password: str) -> dict | None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    row = cur.fetchone()
    conn.close()
    if row and verify_password(password, row["password_hash"]):
        return dict(row)
    return None

"""Unified Wave 1 scout runner: executes all source connectors, filters spam, expires old deadlines."""

from core.classifier import classify_and_filter
from core.database import (
    init_db,
    upsert_opportunity,
    expire_old_opportunities,
    log_scout_run,
)
from sources.remote_feeds import fetch_remote_feeds
from sources.ats_boards import fetch_ats_boards
from sources.india_portals import fetch_india_portals
from sources.creative_writing import fetch_creative_and_writing
from sources.research_india import fetch_india_research_and_policy
from sources.research_global import fetch_global_research_and_fellowships


SOURCE_CONNECTORS = [
    ("Remote Feeds (Remotive/Arbeitnow/Himalayas/WWR/RemoteOK)", fetch_remote_feeds),
    ("Direct ATS (Greenhouse/Lever/Ashby)", fetch_ats_boards),
    ("India Portals (Unstop/Internshala)", fetch_india_portals),
    ("Creative & Writing (ProBlogger/Dribbble/Behance/Fellowships)", fetch_creative_and_writing),
    ("India Research, Core Eng & Policy Institutes", fetch_india_research_and_policy),
    ("Global Research, Space & Fellowships", fetch_global_research_and_fellowships),
]


def run_all_sources() -> dict:
    init_db()
    expired = expire_old_opportunities()

    total_added = 0
    total_updated = 0
    total_skipped = 0
    per_source = {}

    for name, fn in SOURCE_CONNECTORS:
        added = 0
        updated = 0
        skipped = 0
        status = "ok"
        try:
            raw_items = fn() or []
            for raw in raw_items:
                ok, clean, _reason = classify_and_filter(raw)
                if not ok:
                    skipped += 1
                    continue
                res = upsert_opportunity(clean)
                if res == "added":
                    added += 1
                else:
                    updated += 1
        except Exception as e:
            status = f"error: {e}"

        log_scout_run(name, added, updated, skipped, status=status)
        per_source[name] = {"added": added, "updated": updated, "skipped": skipped, "status": status}
        total_added += added
        total_updated += updated
        total_skipped += skipped

    return {
        "status": "ok",
        "added": total_added,
        "updated": total_updated,
        "skipped_spam": total_skipped,
        "expired_cleaned": expired,
        "sources": per_source,
    }


if __name__ == "__main__":
    import json
    summary = run_all_sources()
    print(json.dumps(summary, indent=2))

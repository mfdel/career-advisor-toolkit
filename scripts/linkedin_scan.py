#!/usr/bin/env python3
"""
LinkedIn Job Scan Engine — SQLite store + URL builder.

Provides a high-throughput, low-LLM-cost 4-phase pipeline for scheduled job scanning:
  Phase 0 (Orchestrator):  new-scan-id
  Phase 1 (Harvester):     save-jobs (inserts listings, auto carries forward prior decisions)
  Phase 2 (Orchestrator):  list-unassessed -> shortlist-batch (keep/drop 1-pass LLM screen)
  Phase 3 (JD Fetcher):    list-shortlisted --needs-jd -> save-jds-batch
  Phase 4 (Orchestrator):  dump-jds (full text) -> assess-batch (final fit + reason)
  Reporting:               report --scan-id <SID> / stats

Duplicate-rows + carry-over model:
  Every scan inserts fresh rows for all listings seen. A job URL that was already
  screened/assessed in a prior scan has its verdict carried forward (carried_over=1),
  ensuring it is NEVER re-sent to the LLM while still appearing in this scan's report.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "linkedin_jobs.db"
SWEDEN_GEO_ID = 105117694

# Known LinkedIn geoIds
GEO_IDS: dict[str, int] = {
    "sweden": 105117694,
    "stockholm": 105117694,
    "copenhagen": 90009617,
    "denmark": 104514075,
    "london": 90009495,
    "united_kingdom": 102257491,
    "germany": 101282230,
    "berlin": 106967730,
    "netherlands": 102890719,
    "amsterdam": 106324870,
}

WINDOW_SECONDS: dict[str, int | None] = {
    "24h": 86400,
    "2d": 172800,
    "3d": 259200,
    "7d": 604800,
    "10d": 864000,
    "14d": 1209600,
    "20d": 1728000,
    "30d": 2592000,
    "all": None,
}


def new_scan_id() -> str:
    """Generate a unique timestamped scan identifier."""
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def build_url(window: str = "7d", page: int = 1, geo: str | int = "sweden", keywords: str = "") -> str:
    """Build a search URL for LinkedIn with appropriate filters and pagination."""
    if window not in WINDOW_SECONDS:
        raise ValueError(f"Unknown window '{window}'. Allowed: {list(WINDOW_SECONDS)}")
    if page < 1:
        raise ValueError("page must be >= 1")

    if isinstance(geo, int):
        geo_id = geo
    else:
        geo_id = GEO_IDS.get(str(geo).lower(), SWEDEN_GEO_ID)

    seconds = WINDOW_SECONDS[window]
    start = (page - 1) * 25
    tpr = f"&f_TPR=r{seconds}" if seconds is not None else ""
    kw = f"&keywords={keywords}" if keywords else ""

    return (
        "https://www.linkedin.com/jobs/search/"
        f"?geoId={geo_id}"
        f"{tpr}"
        f"&start={start}"
        f"{kw}"
        "&origin=JOB_SEARCH_PAGE_JOB_FILTER"
        "&refresh=true"
    )


def init_db(conn: sqlite3.Connection) -> None:
    """Initialize SQLite database tables and indices."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id TEXT NOT NULL,
            scan_date TEXT NOT NULL,
            job_url TEXT NOT NULL,
            title TEXT,
            company TEXT,
            location TEXT,
            screened INTEGER DEFAULT 0,
            shortlisted INTEGER DEFAULT 0,
            shortlist_reason TEXT,
            fit TEXT,
            fit_reason TEXT,
            carried_over INTEGER DEFAULT 0,
            time_window TEXT
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs(job_url)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_scan ON jobs(scan_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_screened ON jobs(screened)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_fit ON jobs(fit)")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_url TEXT UNIQUE NOT NULL,
            jd_text TEXT NOT NULL,
            char_count INTEGER,
            fetched_at TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jds_url ON job_descriptions(job_url)")
    conn.commit()


def get_conn(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Get a database connection and ensure tables are created."""
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn


def save_jobs(jobs: list[dict], window: str, scan_id: str, db_path: Path | str | None = None) -> dict:
    """Insert listings for this scan.

    If a job_url was already screened/assessed in a prior scan, copy that verdict
    forward (carried_over=1) so it is not re-sent to the LLM.
    """
    today = date.today().isoformat()
    fresh = carried = 0
    with get_conn(db_path) as conn:
        for j in jobs:
            url = (j.get("url") or "").split("?")[0].rstrip("/")
            if not url:
                continue
            prior = conn.execute(
                """SELECT shortlisted, shortlist_reason, fit, fit_reason
                   FROM jobs WHERE job_url = ? AND screened = 1
                   ORDER BY id DESC LIMIT 1""",
                (url,),
            ).fetchone()
            if prior:
                conn.execute(
                    """INSERT INTO jobs
                       (scan_id, scan_date, job_url, title, company, location,
                        screened, shortlisted, shortlist_reason, fit, fit_reason,
                        carried_over, time_window)
                       VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, 1, ?)""",
                    (
                        scan_id, today, url, j.get("title"), j.get("company"),
                        j.get("location"), prior["shortlisted"], prior["shortlist_reason"],
                        prior["fit"], prior["fit_reason"], window,
                    ),
                )
                carried += 1
            else:
                conn.execute(
                    """INSERT INTO jobs
                       (scan_id, scan_date, job_url, title, company, location,
                        screened, shortlisted, carried_over, time_window)
                       VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0, ?)""",
                    (
                        scan_id, today, url, j.get("title"), j.get("company"),
                        j.get("location"), window,
                    ),
                )
                fresh += 1
        conn.commit()
    return {"scan_id": scan_id, "inserted": fresh + carried, "fresh": fresh, "carried": carried}


def shortlist_batch(items: list[dict], scan_id: str, db_path: Path | str | None = None) -> dict:
    """Phase 2: record the shortlist keep/drop decision for this scan's fresh rows."""
    kept = dropped = 0
    with get_conn(db_path) as conn:
        for it in items:
            url = (it.get("url") or "").split("?")[0].rstrip("/")
            if not url:
                continue
            keep = 1 if it.get("keep", True) else 0
            conn.execute(
                """UPDATE jobs SET screened=1, shortlisted=?, shortlist_reason=?
                   WHERE job_url=? AND scan_id=?""",
                (keep, it.get("reason"), url, scan_id),
            )
            kept += keep
            dropped += 1 - keep
        conn.commit()
    return {"kept": kept, "dropped": dropped}


def save_jd(url: str, jd_text: str, db_path: Path | str | None = None) -> dict:
    """Save or update full job description text for a job URL."""
    clean_url = url.split("?")[0].rstrip("/")
    ts = datetime.now().isoformat(timespec="seconds")
    with get_conn(db_path) as conn:
        conn.execute(
            """INSERT INTO job_descriptions (job_url, jd_text, char_count, fetched_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(job_url) DO UPDATE SET
                 jd_text = excluded.jd_text,
                 char_count = excluded.char_count,
                 fetched_at = excluded.fetched_at""",
            (clean_url, jd_text, len(jd_text), ts),
        )
        conn.commit()
        return {"url": clean_url, "chars": len(jd_text), "fetched_at": ts}


def get_jd(url: str, db_path: Path | str | None = None) -> dict | None:
    """Retrieve stored job description for a URL."""
    clean_url = url.split("?")[0].rstrip("/")
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM job_descriptions WHERE job_url = ?", (clean_url,)
        ).fetchone()
        return dict(row) if row else None


def assess_batch(items: list[dict], scan_id: str, db_path: Path | str | None = None) -> dict:
    """Phase 4: write the final fit verdict + rationale for shortlisted jobs."""
    n = 0
    with get_conn(db_path) as conn:
        for it in items:
            url = (it.get("url") or "").split("?")[0].rstrip("/")
            if not url:
                continue
            cur = conn.execute(
                """UPDATE jobs SET
                     fit=COALESCE(?, fit),
                     fit_reason=COALESCE(?, fit_reason)
                   WHERE job_url=? AND scan_id=?""",
                (it.get("fit"), it.get("reason"), url, scan_id),
            )
            n += cur.rowcount
        conn.commit()
    return {"assessed": n}


def list_unassessed(scan_id: str, db_path: Path | str | None = None) -> list[dict]:
    """Rows in this scan that have NOT been screened before (need Phase 2 shortlist LLM)."""
    with get_conn(db_path) as conn:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM jobs WHERE scan_id=? AND screened=0 ORDER BY id",
                (scan_id,),
            ).fetchall()
        ]


def list_shortlisted(scan_id: str, needs_jd: bool = False, db_path: Path | str | None = None) -> list[dict]:
    """List shortlisted jobs for a scan run."""
    q = "SELECT j.* FROM jobs j WHERE j.scan_id=? AND j.shortlisted=1"
    if needs_jd:
        q += " AND j.job_url NOT IN (SELECT job_url FROM job_descriptions)"
    q += " ORDER BY j.id"
    with get_conn(db_path) as conn:
        return [dict(r) for r in conn.execute(q, (scan_id,)).fetchall()]


def dump_jds(scan_id: str, all_shortlisted: bool = False, db_path: Path | str | None = None) -> list[dict]:
    """Return FULL job-description text for shortlisted jobs in this scan."""
    cond = "" if all_shortlisted else " AND j.fit IS NULL"
    q = (
        "SELECT j.job_url, j.title, j.company, j.location, "
        "d.jd_text, d.char_count "
        "FROM jobs j JOIN job_descriptions d ON j.job_url = d.job_url "
        f"WHERE j.scan_id=? AND j.shortlisted=1{cond} ORDER BY j.id"
    )
    with get_conn(db_path) as conn:
        return [dict(r) for r in conn.execute(q, (scan_id,)).fetchall()]


def report(scan_id: str, db_path: Path | str | None = None) -> dict:
    """Generate summary report for a scan run."""
    with get_conn(db_path) as conn:
        good = [
            dict(r)
            for r in conn.execute(
                "SELECT company, title, location, job_url, fit_reason, carried_over "
                "FROM jobs WHERE scan_id=? AND fit='good' ORDER BY carried_over, id",
                (scan_id,),
            ).fetchall()
        ]
        rejected = [
            dict(r)
            for r in conn.execute(
                "SELECT company, title, location, job_url, fit_reason, carried_over "
                "FROM jobs WHERE scan_id=? AND fit='bad' ORDER BY carried_over, id",
                (scan_id,),
            ).fetchall()
        ]
        counts = conn.execute(
            """SELECT
                 COUNT(*) as total,
                 SUM(CASE WHEN carried_over=1 THEN 1 ELSE 0 END) as carried,
                 SUM(CASE WHEN shortlisted=1 THEN 1 ELSE 0 END) as shortlisted,
                 SUM(CASE WHEN fit='good' THEN 1 ELSE 0 END) as good,
                 SUM(CASE WHEN fit='bad' THEN 1 ELSE 0 END) as bad
               FROM jobs WHERE scan_id=?""",
            (scan_id,),
        ).fetchone()
    return {
        "scan_id": scan_id,
        "counts": {k: (counts[k] or 0) for k in counts.keys()} if counts else {},
        "good_matches": good,
        "rejected": rejected,
    }


def stats(db_path: Path | str | None = None) -> dict:
    """Global telemetry statistics across all scans."""
    with get_conn(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        scans = conn.execute("SELECT COUNT(DISTINCT scan_id) FROM jobs").fetchone()[0]
        carried = conn.execute("SELECT COUNT(*) FROM jobs WHERE carried_over=1").fetchone()[0]
        shortlisted = conn.execute("SELECT COUNT(*) FROM jobs WHERE shortlisted=1").fetchone()[0]
        good = conn.execute("SELECT COUNT(*) FROM jobs WHERE fit='good'").fetchone()[0]
        bad = conn.execute("SELECT COUNT(*) FROM jobs WHERE fit='bad'").fetchone()[0]
        jds = conn.execute("SELECT COUNT(*) FROM job_descriptions").fetchone()[0]
        uniq_assessed = conn.execute(
            "SELECT COUNT(DISTINCT job_url) FROM jobs WHERE fit IS NOT NULL"
        ).fetchone()[0]
    return {
        "total_rows": total,
        "scans": scans,
        "carried_rows": carried,
        "shortlisted_rows": shortlisted,
        "good_rows": good,
        "bad_rows": bad,
        "unique_jobs_assessed": uniq_assessed,
        "jds": jds,
        "db": str(db_path or DEFAULT_DB_PATH),
    }


def main() -> None:
    p = argparse.ArgumentParser(description="LinkedIn Job Scan CLI helper")
    p.add_argument("--db", type=Path, default=None, help="Custom SQLite database path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("new-scan-id", help="Print a fresh scan_id for a run")

    pu = sub.add_parser("url", help="Generate search URL")
    pu.add_argument("--window", default="7d", choices=list(WINDOW_SECONDS))
    pu.add_argument("--page", type=int, default=1)
    pu.add_argument("--geo", default="sweden", help="Location key or numeric geoId")
    pu.add_argument("--keywords", default="", help="Optional keyword query")

    ps = sub.add_parser("save-jobs", help="Phase 1: insert harvested job listings")
    ps.add_argument("--scan-id", required=True)
    ps.add_argument("--window", default="7d", choices=list(WINDOW_SECONDS))
    ps.add_argument("--json", required=True, help="JSON array of {url, title, company, location}")

    plu = sub.add_parser("list-unassessed", help="Phase 2: list new jobs needing shortlist LLM")
    plu.add_argument("--scan-id", required=True)

    psb = sub.add_parser("shortlist-batch", help="Phase 2: record keep/drop decisions")
    psb.add_argument("--scan-id", required=True)
    psb.add_argument("--json", required=True, help="JSON array of {url, keep: bool, reason: str}")

    pls = sub.add_parser("list-shortlisted", help="Phase 3: list shortlisted jobs")
    pls.add_argument("--scan-id", required=True)
    pls.add_argument("--needs-jd", action="store_true", help="Only jobs missing JDs")

    pjd = sub.add_parser("save-jd", help="Save full JD text for single URL")
    pjd.add_argument("--url", required=True)
    pjd.add_argument("--jd", help="JD text; if omitted, read from stdin")

    pjdb = sub.add_parser("save-jds-batch", help="Phase 3: save multiple JDs")
    pjdb.add_argument("--json", required=True, help="JSON array of {url, jd}")

    pdj = sub.add_parser("dump-jds", help="Phase 4: dump full JD text for final assessment")
    pdj.add_argument("--scan-id", required=True)
    pdj.add_argument("--all", action="store_true", help="Include already-assessed jobs")

    pab = sub.add_parser("assess-batch", help="Phase 4: record final fit decisions")
    pab.add_argument("--scan-id", required=True)
    pab.add_argument("--json", required=True, help="JSON array of {url, fit: 'good'|'bad', reason: str}")

    prep = sub.add_parser("report", help="Generate scan report")
    prep.add_argument("--scan-id", required=True)

    sub.add_parser("stats", help="Global scan statistics")

    args = p.parse_args()

    if args.cmd == "new-scan-id":
        print(new_scan_id())
    elif args.cmd == "url":
        print(build_url(args.window, args.page, args.geo, args.keywords))
    elif args.cmd == "save-jobs":
        data = json.loads(args.json)
        print(json.dumps(save_jobs(data, args.window, args.scan_id, args.db), indent=2))
    elif args.cmd == "list-unassessed":
        print(json.dumps(list_unassessed(args.scan_id, args.db), indent=2))
    elif args.cmd == "shortlist-batch":
        data = json.loads(args.json)
        print(json.dumps(shortlist_batch(data, args.scan_id, args.db), indent=2))
    elif args.cmd == "list-shortlisted":
        print(json.dumps(list_shortlisted(args.scan_id, args.needs_jd, args.db), indent=2))
    elif args.cmd == "save-jd":
        import sys
        jd_text = args.jd if args.jd is not None else sys.stdin.read()
        print(json.dumps(save_jd(args.url, jd_text, args.db), indent=2))
    elif args.cmd == "save-jds-batch":
        items = json.loads(args.json)
        results = [save_jd(it["url"], it["jd"], args.db) for it in items]
        print(json.dumps({"saved": len(results), "items": results}, indent=2))
    elif args.cmd == "dump-jds":
        print(json.dumps(dump_jds(args.scan_id, args.all, args.db), indent=2))
    elif args.cmd == "assess-batch":
        data = json.loads(args.json)
        print(json.dumps(assess_batch(data, args.scan_id, args.db), indent=2))
    elif args.cmd == "report":
        print(json.dumps(report(args.scan_id, args.db), indent=2))
    elif args.cmd == "stats":
        print(json.dumps(stats(args.db), indent=2))


if __name__ == "__main__":
    main()


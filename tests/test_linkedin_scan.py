import json
import sqlite3
import pytest
from pathlib import Path

from scripts.linkedin_scan import (
    build_url,
    init_db,
    new_scan_id,
    save_jobs,
    shortlist_batch,
    save_jd,
    get_jd,
    dump_jds,
    assess_batch,
    list_unassessed,
    list_shortlisted,
    report,
    stats,
)


@pytest.fixture
def temp_db(tmp_path: Path):
    db_path = tmp_path / "test_linkedin.db"
    conn = sqlite3.connect(db_path)
    init_db(conn)
    conn.close()
    return db_path


def test_build_url():
    url = build_url(window="7d", page=1, geo="sweden", keywords="Staff ML")
    assert "geoId=105117694" in url
    assert "f_TPR=r604800" in url
    assert "start=0" in url
    assert "keywords=Staff ML" in url

    url2 = build_url(window="24h", page=2, geo="copenhagen")
    assert "geoId=90009617" in url2
    assert "f_TPR=r86400" in url2
    assert "start=25" in url2

    with pytest.raises(ValueError):
        build_url(window="invalid_window")

    with pytest.raises(ValueError):
        build_url(page=0)


def test_new_scan_id():
    sid = new_scan_id()
    assert len(sid) == 15
    assert "-" in sid


def test_job_scan_lifecycle_and_carryover(temp_db: Path):
    sid1 = "scan-001"
    jobs_batch_1 = [
        {
            "url": "https://www.linkedin.com/jobs/view/1001",
            "title": "Director of ML",
            "company": "Sentry AI",
            "location": "San Francisco, CA",
        },
        {
            "url": "https://www.linkedin.com/jobs/view/1002",
            "title": "Junior Data Analyst",
            "company": "Agency XYZ",
            "location": "Remote",
        },
    ]

    # 1. Save jobs
    res1 = save_jobs(jobs_batch_1, "7d", sid1, db_path=temp_db)
    assert res1["inserted"] == 2
    assert res1["fresh"] == 2
    assert res1["carried"] == 0

    # 2. List unassessed
    unassessed = list_unassessed(sid1, db_path=temp_db)
    assert len(unassessed) == 2

    # 3. Shortlist batch
    shortlist_decisions = [
        {"url": "https://www.linkedin.com/jobs/view/1001", "keep": True, "reason": "Strong leadership fit"},
        {"url": "https://www.linkedin.com/jobs/view/1002", "keep": False, "reason": "Junior role / out of band"},
    ]
    s_res = shortlist_batch(shortlist_decisions, sid1, db_path=temp_db)
    assert s_res["kept"] == 1
    assert s_res["dropped"] == 1

    # 4. List shortlisted
    shortlisted = list_shortlisted(sid1, db_path=temp_db)
    assert len(shortlisted) == 1
    assert shortlisted[0]["job_url"] == "https://www.linkedin.com/jobs/view/1001"

    # 5. Save JD
    save_jd("https://www.linkedin.com/jobs/view/1001", "Full JD text for Sentry AI Director role", db_path=temp_db)
    jd_row = get_jd("https://www.linkedin.com/jobs/view/1001", db_path=temp_db)
    assert jd_row is not None
    assert "Full JD text" in jd_row["jd_text"]

    # 6. Dump JDs
    jds_to_assess = dump_jds(sid1, db_path=temp_db)
    assert len(jds_to_assess) == 1
    assert jds_to_assess[0]["company"] == "Sentry AI"

    # 7. Assess batch
    assess_res = assess_batch(
        [{"url": "https://www.linkedin.com/jobs/view/1001", "fit": "good", "reason": "Ideal Tier 3 opportunity"}],
        sid1,
        db_path=temp_db,
    )
    assert assess_res["assessed"] == 1

    # 8. Report
    rep = report(sid1, db_path=temp_db)
    assert rep["counts"]["total"] == 2
    assert rep["counts"]["good"] == 1
    assert len(rep["good_matches"]) == 1

    # 9. Test carry-over in Scan 2
    sid2 = "scan-002"
    jobs_batch_2 = [
        {
            "url": "https://www.linkedin.com/jobs/view/1001",  # Seen & assessed in scan 1
            "title": "Director of ML",
            "company": "Sentry AI",
            "location": "San Francisco, CA",
        },
        {
            "url": "https://www.linkedin.com/jobs/view/1003",  # Brand new job
            "title": "Staff ML Platform Engineer",
            "company": "Beacon Robotics",
            "location": "San Francisco, CA",
        },
    ]

    res2 = save_jobs(jobs_batch_2, "7d", sid2, db_path=temp_db)
    assert res2["inserted"] == 2
    assert res2["fresh"] == 1
    assert res2["carried"] == 1

    unassessed_2 = list_unassessed(sid2, db_path=temp_db)
    assert len(unassessed_2) == 1
    assert unassessed_2[0]["job_url"] == "https://www.linkedin.com/jobs/view/1003"

    rep2 = report(sid2, db_path=temp_db)
    assert rep2["counts"]["carried"] == 1
    assert len(rep2["good_matches"]) == 1
    assert rep2["good_matches"][0]["carried_over"] == 1

    # 10. Global stats
    st = stats(db_path=temp_db)
    assert st["total_rows"] == 4
    assert st["scans"] == 2
    assert st["good_rows"] == 2
    assert st["jds"] == 1


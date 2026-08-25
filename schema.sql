-- SQLite schema for career-advisor-toolkit LinkedIn Job Scanner
-- Supports two-stage LLM fit evaluation with automatic verdict carry-over.

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id TEXT NOT NULL,          -- Identifier per scan run (e.g. 20260825-143012)
    scan_date TEXT NOT NULL,        -- Date of this scan (YYYY-MM-DD)
    job_url TEXT NOT NULL,          -- Canonical LinkedIn job URL (/jobs/view/<id>)
    title TEXT,                     -- Extracted job title
    company TEXT,                   -- Employer / Company name
    location TEXT,                  -- Geographic location
    screened INTEGER DEFAULT 0,     -- 1 once shortlist keep/drop decision exists
    shortlisted INTEGER DEFAULT 0,  -- 1 if kept as potential match (Phase 2)
    shortlist_reason TEXT,          -- Reason for keeping/dropping at title screen
    fit TEXT,                       -- 'good' | 'bad' | NULL (Phase 4 final decision)
    fit_reason TEXT,                -- Final assessment summary from full JD
    carried_over INTEGER DEFAULT 0, -- 1 if row reused prior scan verdict (zero LLM cost)
    time_window TEXT                -- Time filter window (e.g. '7d', '24h', '30d')
);

CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs(job_url);
CREATE INDEX IF NOT EXISTS idx_jobs_scan ON jobs(scan_id);
CREATE INDEX IF NOT EXISTS idx_jobs_screened ON jobs(screened);
CREATE INDEX IF NOT EXISTS idx_jobs_fit ON jobs(fit);

CREATE TABLE IF NOT EXISTS job_descriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_url TEXT UNIQUE NOT NULL,   -- Canonical job URL
    jd_text TEXT NOT NULL,          -- Full un-truncated job description text
    char_count INTEGER,             -- Character length of the description
    fetched_at TEXT NOT NULL        -- ISO timestamp when fetched
);

CREATE INDEX IF NOT EXISTS idx_jds_url ON job_descriptions(job_url);


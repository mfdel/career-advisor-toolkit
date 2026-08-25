# Career Advisor Toolkit — Operating Guide

This repository contains an autonomous operations suite for technical career management, automated job market scanning, ATS resume optimization, and programmatic 1-page Word/PDF document generation.

---

## 1. System Architecture

```
[ Scheduled LinkedIn Scan ]
  Phase 0: Generate scan ID
  Phase 1: Harvest listings (Harvester Subagent -> SQLite)
  Phase 2: Shortlist unassessed jobs (1 batched LLM call)
  Phase 3: Fetch full JDs for shortlist (JD Fetcher Subagent)
  Phase 4: Deep fit assessment (1 batched LLM call)
       │
       ▼
[ ATS CV Optimization ]
  Phase 1: Extract JD hard skills & domain keywords
  Phase 2: Baseline match score & gap detection
  Phase 3: Light-touch CV tailoring (title mirroring, bullet re-keying)
       │
       ▼
[ Programmatic 1-Page Layout Engine ]
  DOCX XML Surgery -> Banner overflow check -> 10-Rung Lever Ladder -> PyMuPDF Measurement -> 1-Page PDF
```

---

## 2. Environment & Tooling

- **Python Version:** Python 3.12 managed via `uv`
- **Dependencies:** `lxml`, `pymupdf` (fitz), `pytest`, `ruff`
- **Setup Commands:**
  ```bash
  uv venv --python 3.12
  source .venv/bin/activate
  uv pip install -e ".[dev]"
  ```

---

## 3. CLI Commands

```bash
# 1. Job Scanning State Machine
python scripts/linkedin_scan.py new-scan-id
python scripts/linkedin_scan.py url --window 7d --page 1 --geo sweden
python scripts/linkedin_scan.py save-jobs --scan-id <SID> --window 7d --json '[...]'
python scripts/linkedin_scan.py list-unassessed --scan-id <SID>
python scripts/linkedin_scan.py shortlist-batch --scan-id <SID> --json '[{"url": "...", "keep": true, "reason": "..."}]'
python scripts/linkedin_scan.py dump-jds --scan-id <SID>
python scripts/linkedin_scan.py assess-batch --scan-id <SID> --json '[{"url": "...", "fit": "good", "reason": "..."}]'
python scripts/linkedin_scan.py report --scan-id <SID>

# 2. ATS CV Evaluation
python scripts/ats_optimizer.py --cv examples/sample_base_cv.md --jd examples/sample_job_description.md

# 3. 1-Page Word & PDF Compilation
python scripts/cv_docx_build.py examples/sample_base_cv.md --out-dir ./output --name "Alex_Morgan"
python scripts/cv_docx_build.py examples/sample_base_cv.md --dry-run   # skip Word export, verify XML injection

# 4. Template Header & Margin Patcher
python scripts/fix_cv_docx_page_top.py templates/cv_template_photo.docx --in-place
```

---

## 4. Testing & Code Quality

```bash
# Run unit tests
pytest tests/ -v

# Run linting
ruff check .
```


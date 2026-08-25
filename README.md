# Career Advisor Toolkit 🎯💼

> **Autonomous career operations suite: scheduled job discovery, two-stage LLM fit evaluation, ATS keyword optimization, and programmatic 1-page Word/PDF document generation.**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tested with Pytest](https://img.shields.io/badge/Tested%20with-Pytest-yellow.svg)](tests/)
[![Architecture: Agentic](https://img.shields.io/badge/Architecture-Autonomous%20Multi--Agent-purple.svg)](.github/agents/)

---

## Overview

Finding high-conviction executive and engineering leadership roles requires systematic market discovery, precise role-to-candidate alignment, and flawless document delivery.

**Career Advisor Toolkit** is an open-source, production-tested operations suite uniting:
1. **Automated Scheduled Job Scanning:** A 4-phase state machine with a SQLite store that reduces LLM token costs by **~80%** through 2-stage batched reasoning and automatic historical verdict carry-over.
2. **ATS Resume Optimization & Gap Analysis:** Systematically extracts hard skills, domain concepts, and action verbs from Job Descriptions (JDs), evaluating candidate CVs against an 85%+ keyword threshold without inventing experience.
3. **Programmatic 1-Page Layout Engine (10-Rung Lever Ladder):** Automated DOCX XML surgery and PyMuPDF measurement loop that walks an ordered ladder of typographic levers to guarantee an exact 1-page fit in Microsoft Word and PDF formats.
4. **Career Strategy & Intelligence Framework:** Structured playbooks for Tier A/B/C target evaluation, high-converting outreach messages, career trajectory positioning, and 360° company deep dives.

---

## 1. System Architecture

```mermaid
flowchart TD
    subgraph S1 ["1. Scheduled Job Discovery & Fit Engine"]
        direction TB
        Harvester["Phase 1: Listings Harvester<br/>(Scrape titles/companies/URLs across pages)"]
        SQLite["SQLite Store (linkedin_jobs.db)<br/>Auto carry-over of prior verdicts"]
        Shortlist["Phase 2: LLM Shortlist (1 batched call)<br/>High-recall title/company screen"]
        JDFetcher["Phase 3: JD Fetcher<br/>Extract full JD for new shortlist"]
        DeepAssess["Phase 4: LLM Fit Verdict (1 batched call)<br/>Final match decision + reasoning"]
        Harvester --> SQLite
        SQLite --> Shortlist --> JDFetcher --> DeepAssess
    end

    subgraph S2 ["2. ATS Keyword Matcher & CV Tailoring"]
        direction TB
        JDAnalysis["Phase 1: JD Signal Extraction<br/>Hard requirements, synonyms, verbs"]
        BaselineScore["Phase 2: Baseline ATS Match %"]
        LightTouchTailoring["Phase 3: Light-Touch CV Tailoring<br/>Exact title mirror, re-keyed bullets, 100% factual"]
        JDAnalysis --> BaselineScore --> LightTouchTailoring
    end

    subgraph S3 ["3. 10-Rung Lever Ladder & 1-Page Layout Engine"]
        direction TB
        DocxSurgery["DOCX XML Injection & Banner Fit<br/>Summary height check + Icon drift auto-alignment"]
        LeverLadder["10-Rung Lever Ladder<br/>(L0 defaults → L1-L8 spacing/font reduction → L9 no-photo)"]
        PDFMeasure["PDF Measurement (PyMuPDF)<br/>Exact 1-page verification + fill % calculation"]
        DocxSurgery --> LeverLadder --> PDFMeasure
    end

    DeepAssess ==>|Target Job Description| S2
    LightTouchTailoring ==>|Tailored Markdown CV| S3
    PDFMeasure ==> Export(["Submission-Ready 1-Page PDF & DOCX"])
```

---

## 2. Core Subsystems

### A. 4-Phase Scheduled Job Scan (Low-Token SQLite Pipeline)

The job scan pipeline is engineered to eliminate browser noise and minimize LLM calls. Each scan processes dozens of search pages with **exactly two batched LLM reasoning calls total**:

```
[ Phase 0: Generate Scan ID ]
       │
       ▼
[ Phase 1: Harvester Subagent ] ──► Scrapes all pages (title/company/location/url)
       │                             Auto-carries prior decisions (carried_over=1)
       ▼
[ Phase 2: Orchestrator LLM ]   ──► 1 Batched Call: screens never-before-seen jobs (High Recall)
       │
       ▼
[ Phase 3: JD Fetcher Subagent] ──► Opens only newly-shortlisted ads, extracts full descriptions
       │
       ▼
[ Phase 4: Orchestrator LLM ]   ──► 1 Batched Call: reads full JDs, commits final fit verdicts & reasons
       │
       ▼
[ Final Scan Report & Stats ]   ──► report --scan-id <SID>
```

#### Why Historical Carry-Over Matters
In a recurring weekly scan, 60–80% of listings are positions seen in previous weeks. When `save-jobs` detects a URL previously screened or assessed, it immediately copies the historical verdict forward (`carried_over=1`). **These jobs are never re-sent to the LLM**, slashing API costs while keeping the final report complete.

---

### B. ATS Keyword Matcher & CV Tailoring Engine

The ATS engine evaluates candidate resumes against real-world parser heuristics:
- **Signal Extraction:** Dissects the job description into Hard Technical Skills, Domain Concepts, Action Verbs, and Culture/Leadership Signals.
- **Match Scoring:** `Match Score = (Matched Hard Keywords / Total Hard Keywords) * 100`.
- **Light-Touch Tailoring Rules:**
  - **Exact Title Mirroring:** Tagline anchors directly to the JD title.
  - **Re-Keyed Bullets:** Injects matching synonyms where truthful (e.g. swapping generic "machine learning models" for "real-time decision intelligence").
  - **Factual Integrity:** Zero invented metrics or employers. All dates, numbers, and companies are preserved verbatim.
  - **ATS Hygiene:** Single-column layout, standard section headers, hyphen `-` bullets, zero em-dashes (`—`).

---

### C. 10-Rung Lever Ladder (Word & PDF Layout Engine)

Fitting a comprehensive executive resume onto **exactly one page** traditionally requires 15+ minutes of manual spacing adjustments. The toolkit automates this in seconds via programmatic DOCX XML surgery.

#### The 10-Rung Lever Ladder
The ladder applies typographic levers in order of visual impact. The **first rung that achieves an exact 1-page fit wins**:

| Rung | Lever Name | Technical Action Applied | Visual Impact |
|---|---|---|---|
| **L0** | `Template Defaults` | 9pt body, 9pt core expertise, 8pt toolkit, 3pt bullet gaps | Baseline |
| **L1** | `Close Bullet Gaps` | Space-before on experience bullets: `3pt → 0pt` | Minimal |
| **L2** | `Tighten Role Gaps` | Space-above each role after the first: `→ 3pt` | Minimal |
| **L3** | `Core Expertise 8.5pt` | Core expertise font size: `9pt → 8.5pt` | Subtle |
| **L4** | `Tighten Section Headings` | Space-above major headings: `→ 6pt` | Clean |
| **L5** | `Body Bullets 8.5pt` | Experience bullet font size: `9pt → 8.5pt` | First text reduction |
| **L6** | `Core Expertise 8pt` | Core expertise font size: `8.5pt → 8pt` | Compact |
| **L7** | `Line Spacing 1.10` | Line spacing on role headers & titles: `1.15 → 1.10` | Tight |
| **L8** | `Body Bullets 8pt` | Experience bullet font size: `8.5pt → 8pt` | Floor for text |
| **L9** | `Drop Profile Photo` | Switches to designed no-photo template layout | Last resort |

#### Banner Overflow & Icon Alignment
- **Summary Overflow Detection:** If an extended summary spills past the dark navy contact line (`116.15pt`), the engine auto-scales summary text down to 8pt in 0.5pt increments.
- **Icon Centering:** Contact icons (mail, phone, location, LinkedIn) are anchored in the background art; the engine measures vertical drift and dynamically adjusts space-before to align text within **$\pm 0.3$ pt**.
- **Printer Clamp Fix (`fix_cv_docx_page_top.py`):** Patches Word's schema-invalid `<w:hdr/>` repair bug and injects a negative top margin (`w:top="-100"`) to bypass macOS printer minimum clamps.

---

## 3. Exemplars & Strategy Showcase (`examples/`)

The repository includes a complete suite of production-grade exemplars built on a realistic engineering leadership persona (**Alex Morgan**, Staff AI Engineer & ML Lead):

| Exemplar Document | Description |
|---|---|
| 📄 [`sample_base_cv.md`](examples/sample_base_cv.md) | Canonical base Markdown CV featuring distributed ML systems & team leadership. |
| 📋 [`sample_job_description.md`](examples/sample_job_description.md) | Target JD for *Director of Machine Learning & Applied AI* at a fintech scale-up. |
| 🎯 [`sample_tailored_cv.md`](examples/sample_tailored_cv.md) | ATS-optimized tailored CV achieving a **92.3% match score**. |
| 📊 [`sample_ats_analysis.md`](examples/sample_ats_analysis.md) | Comprehensive keyword coverage and gap analysis breakdown. |
| ✉️ [`sample_cover_letter.md`](examples/sample_cover_letter.md) | 4-paragraph high-converting cover letter using the hook + proof framework. |
| 🗺️ [`wishlist_and_job_search_criteria.md`](examples/career_strategy/wishlist_and_job_search_criteria.md) | Tier A/B/C target fit definitions, comp floors ($240k+), and ruled-out categories. |
| 💬 [`outreach_messaging_playbook.md`](examples/career_strategy/outreach_messaging_playbook.md) | InMail templates, warm intro requests, cold DMs, and post-event follow-up cadences. |
| 🧭 [`career_trajectory_analysis.md`](examples/career_strategy/career_trajectory_analysis.md) | Speedboat vs. Tanker analysis, rare differentiator narrative, and 12-month growth plan. |
| 🔬 [`sample_company_deepdive_fintech_ai.md`](examples/company_deepdives/sample_company_deepdive_fintech_ai.md) | 360° company teardown of *Sentry Financial AI* (funding, stack, leadership, interview Qs). |

---

## 4. Quickstart & CLI Reference

### Installation

```bash
# Clone the repository
git clone https://github.com/mfdel/career-advisor-toolkit.git
cd career-advisor-toolkit

# Create Python 3.12 virtual environment with uv
uv venv --python 3.12
source .venv/bin/activate

# Install dependencies and dev tools
uv pip install -e ".[dev]"
```

### 1. Running the LinkedIn Job Scanner

```bash
# Generate a unique scan ID
SID=$(python scripts/linkedin_scan.py new-scan-id)

# Build search URL
python scripts/linkedin_scan.py url --window 7d --page 1 --geo sweden

# Insert harvested listings (with auto carry-over)
python scripts/linkedin_scan.py save-jobs --scan-id "$SID" --window 7d --json '[{"url":"https://linkedin.com/jobs/view/1001","title":"Staff MLE","company":"Apex","location":"San Francisco"}]'

# List unassessed listings for Phase 2 LLM Shortlist
python scripts/linkedin_scan.py list-unassessed --scan-id "$SID"

# Save Phase 2 shortlist decisions
python scripts/linkedin_scan.py shortlist-batch --scan-id "$SID" --json '[{"url":"https://linkedin.com/jobs/view/1001","keep":true,"reason":"Strong systems fit"}]'

# Dump full JDs for Phase 4 Final Assessment
python scripts/linkedin_scan.py dump-jds --scan-id "$SID"

# Save final verdicts
python scripts/linkedin_scan.py assess-batch --scan-id "$SID" --json '[{"url":"https://linkedin.com/jobs/view/1001","fit":"good","reason":"Top Tier 3 opportunity"}]'

# Generate final scan report
python scripts/linkedin_scan.py report --scan-id "$SID"
```

### 2. ATS Resume Optimization

```bash
# Evaluate ATS keyword match and formatting hygiene
python scripts/ats_optimizer.py \
  --cv examples/sample_base_cv.md \
  --jd examples/sample_job_description.md

# Output as structured JSON
python scripts/ats_optimizer.py \
  --cv examples/sample_base_cv.md \
  --jd examples/sample_job_description.md \
  --json
```

### 3. Programmatic 1-Page Word & PDF Compilation

```bash
# Build 1-page Word CV and PDF via the 10-rung lever ladder
python scripts/cv_docx_build.py examples/sample_tailored_cv.md --out-dir ./output --name "Alex_Morgan_SentryAI"

# Dry-run mode (validates XML injection without Microsoft Word export)
python scripts/cv_docx_build.py examples/sample_base_cv.md --dry-run --out-dir ./output
```

---

## 5. Agent Personas & Prompt Workflows

The toolkit includes specialized agent personas and prompt playbooks ready for GitHub Copilot Agent Mode and Claude Code:

- **`.github/agents/career-development-advisor.agent.md`**: Strategic trajectory mapping and leadership coaching.
- **`.github/agents/job-application-advisor.agent.md`**: Role fit reports, company research, and application Q&A.
- **`.github/agents/networking-advisor.agent.md`**: High-specificity outreach messages and InMail drafting.
- **`.github/agents/linkedin-listings-harvester.agent.md`**: Phase 1 listings harvest subagent.
- **`.github/agents/linkedin-jd-fetcher.agent.md`**: Phase 3 full description extraction subagent.
- **`.github/prompts/cv-customize.prompt.md`**: Light-touch ATS CV customization playbook.
- **`.github/prompts/cover-letter.prompt.md`**: 4-paragraph cover letter generator.
- **`.github/prompts/linkedin-scan.prompt.md`**: 4-phase scheduled job market scan playbook.
- **`.github/prompts/company-research.prompt.md`**: 360° company intelligence teardown.

---

## 6. Running Tests

```bash
# Run all unit tests
pytest tests/ -v

# Run linter
ruff check .
```

---

## License

MIT License. Built and maintained by [M. Fuat Deligoz](https://github.com/mfdel).


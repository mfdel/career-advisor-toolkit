# Career Advisor Toolkit — GitHub Copilot Instructions

You are operating within the **Career Advisor Toolkit** repository — an autonomous operations suite for job market intelligence, ATS CV optimization, and programmatic 1-page Word/PDF document generation.

## Core Rules & Architecture

1. **Context Isolation:**
   - Always run browser harvesting and scraping inside subagents (`LinkedIn Listings Harvester` and `LinkedIn JD Fetcher`) to prevent large HTML/DOM dumps from cluttering the conversation context.
2. **Two-Stage LLM Fit Evaluation:**
   - Never send duplicate or already-decided jobs to the LLM. Always query `scripts/linkedin_scan.py list-unassessed` for Phase 2, and `scripts/linkedin_scan.py dump-jds` for Phase 4.
   - Batch all shortlist decisions (`shortlist-batch`) and assessment decisions (`assess-batch`) in single turns.
3. **ATS CV Tailoring (Light-Touch):**
   - Maintain 100% factual fidelity. Never invent skills, metrics, or employers.
   - Enforce ATS rules: single-column layout, standard headers (`## Experience`, `## Education`, `## Core Expertise`), no tables in experience, plain `-` bullets, zero em-dashes (`—`).
4. **Document Generation (10-Rung Lever Ladder):**
   - Use `scripts/cv_docx_build.py` to fit Markdown CVs into the designed Word template.
   - Word top-margin printer clamp and empty header schema issues are patched via `scripts/fix_cv_docx_page_top.py`.


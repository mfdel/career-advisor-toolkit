---
description: "Execute a scheduled or ad-hoc 4-phase LinkedIn job scan using 2-stage LLM fit evaluation."
---

# Execute LinkedIn Job Market Scan

Orchestrate a complete 4-phase LinkedIn job scan, persisting listings to SQLite, executing a high-recall shortlist pass, extracting full JDs, and performing deep fit scoring with exactly 2 batched LLM calls.

## Steps

1. **Phase 0: Generate Scan ID**
   ```bash
   SID=$(python scripts/linkedin_scan.py new-scan-id)
   ```

2. **Phase 1: Listings Harvest (Subagent)**
   - Dispatch `LinkedIn Listings Harvester` across target search pages (`--window 7d --pages 10`).
   - Harvester saves listings via `python scripts/linkedin_scan.py save-jobs --scan-id $SID ...`.
   - Prior decisions are automatically carried forward (`carried_over=1`).

3. **Phase 2: Shortlist Potential Matches (1 LLM Call)**
   - Pull never-before-screened jobs:
     ```bash
     python scripts/linkedin_scan.py list-unassessed --scan-id $SID
     ```
   - Evaluate title, company, and location against target criteria.
   - Record keep/drop decisions in one batch:
     ```bash
     python scripts/linkedin_scan.py shortlist-batch --scan-id $SID --json '[...]'
     ```

4. **Phase 3: Fetch Full JDs (Subagent)**
   - Identify newly shortlisted jobs missing descriptions:
     ```bash
     python scripts/linkedin_scan.py list-shortlisted --scan-id $SID --needs-jd
     ```
   - Dispatch `LinkedIn JD Fetcher` to extract full text and save via `save-jds-batch`.

5. **Phase 4: Deep Fit Assessment (1 LLM Call)**
   - Pull full job descriptions:
     ```bash
     python scripts/linkedin_scan.py dump-jds --scan-id $SID
     ```
   - Make final `good` / `bad` verdicts with 1–2 sentence reasoning per job.
   - Commit all verdicts in one batch:
     ```bash
     python scripts/linkedin_scan.py assess-batch --scan-id $SID --json '[...]'
     ```

6. **Reporting**
   ```bash
   python scripts/linkedin_scan.py report --scan-id $SID
   ```


---
description: "Tailor a base Markdown CV for a specific job ad using ATS keyword optimization and light-touch factual editing."
---

# Tailor CV for Target Job Ad (ATS-Optimized, Light-Touch)

Produce an ATS-optimized, role-tailored version of a candidate's base CV for a target job ad. Maximize ATS keyword pass rates while preserving 100% factual accuracy and core metrics.

## Inputs
- **Base CV Path:** Path to candidate's base Markdown CV
- **Target Job Description:** Job ad URL or pasted text
- **Output Path:** Destination for tailored Markdown CV

## Operating Procedure

1. **JD Signal Extraction:**
   - Extract exact target title, seniority, domain, technical tools, domain concepts, and action verbs.
2. **Baseline Match Assessment:**
   - Run `python scripts/ats_optimizer.py --cv <base_cv> --jd <target_jd>` to identify missing high-leverage keywords.
3. **Light-Touch Tailoring:**
   - **Tagline:** Mirror the exact job title and top 2–3 domain themes.
   - **Summary:** Reframe the 3–4 sentence executive summary to highlight matching domain achievements and environment fit.
   - **Core Expertise:** Curate 6–8 high-priority bullets reflecting JD requirements.
   - **Experience:** Inject relevant JD terminology into bullet points where factually true; keep all numbers and outcomes intact.
   - **Technical Skills:** Add missing technical keywords candidate possesses.
4. **ATS Hygiene Verification:**
   - Single-column structure, standard section headings (`## Experience`, `## Education`, etc.), plain hyphen `-` bullets, zero em-dashes (`—`).
5. **1-Page Word & PDF Compilation:**
   - Compile through the lever ladder:
     ```bash
     python scripts/cv_docx_build.py <tailored_cv.md> --out-dir ./output
     ```


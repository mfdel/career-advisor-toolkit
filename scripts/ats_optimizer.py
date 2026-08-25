#!/usr/bin/env python3
"""
ATS CV Optimizer & Keyword Matcher.

Analyzes Job Descriptions (JDs), extracts ATS signal keywords (tools, domain concepts,
action verbs, culture signals), evaluates candidate Markdown CVs, computes match scores,
identifies keyword gaps, and verifies ATS formatting compliance rules.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class JDAnalysis:
    title: str = ""
    seniority: str = ""
    domain: str = ""
    hard_skills: list[str] = field(default_factory=list)
    domain_concepts: list[str] = field(default_factory=list)
    action_verbs: list[str] = field(default_factory=list)
    culture_signals: list[str] = field(default_factory=list)


@dataclass
class ATSReport:
    baseline_match_score: float
    total_hard_keywords: int
    matched_keywords: list[str]
    missing_keywords: list[str]
    formatting_issues: list[str]
    recommendations: list[str]


# Common tech and AI/ML keywords for heuristic extraction
TECH_KEYWORDS = [
    "python", "sql", "r", "c++", "rust", "scala", "java", "typescript", "go",
    "pytorch", "tensorflow", "scikit-learn", "xgboost", "lightgbm", "keras", "jax",
    "llm", "llms", "rag", "agents", "langchain", "llamaindex", "transformers", "openai",
    "bert", "huggingface", "fine-tuning", "prompt engineering",
    "docker", "kubernetes", "k8s", "aws", "gcp", "azure", "databricks", "snowflake",
    "dbt", "spark", "kafka", "airflow", "mlflow", "kubeflow", "ray", "fastapi", "flask",
    "ci/cd", "git", "github actions", "terraform", "triton", "onnx", "tensorrt",
]

DOMAIN_KEYWORDS = [
    "decision intelligence", "pricing", "forecasting", "time series", "nlp",
    "computer vision", "recommendation systems", "ranking", "churn", "propensity",
    "credit risk", "fraud detection", "anomaly detection", "a/b testing",
    "causal inference", "optimization", "supply chain", "deep learning",
    "machine learning", "data science", "data engineering", "feature store",
    "vector database", "semantic search", "embeddings",
]

ACTION_VERBS = [
    "architect", "design", "lead", "manage", "deploy", "scale", "optimize",
    "build", "spearhead", "deliver", "partner", "collaborate", "implement",
    "operationalize", "mentor", "establish", "drive", "execute",
]


def extract_keywords_from_text(text: str) -> JDAnalysis:
    """Extract hard skills, domain concepts, and action verbs from JD text."""
    lower = text.lower()
    analysis = JDAnalysis()

    # Title heuristics
    first_lines = [line.strip() for line in text.splitlines() if line.strip()][:5]
    for line in first_lines:
        if any(w in line.lower() for w in ["lead", "manager", "engineer", "scientist", "head", "director", "architect"]):
            analysis.title = line.replace("#", "").strip()
            break

    # Seniority
    if any(w in lower for w in ["director", "head of", "vp"]):
        analysis.seniority = "Director / Executive"
    elif any(w in lower for w in ["staff", "principal"]):
        analysis.seniority = "Staff / Principal"
    elif any(w in lower for w in ["lead", "manager"]):
        analysis.seniority = "Lead / Manager"
    elif "senior" in lower:
        analysis.seniority = "Senior"
    else:
        analysis.seniority = "Mid / Professional"

    # Match tech keywords
    for kw in TECH_KEYWORDS:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, lower):
            analysis.hard_skills.append(kw)

    # Match domain keywords
    for kw in DOMAIN_KEYWORDS:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, lower):
            analysis.domain_concepts.append(kw)

    # Match action verbs
    for verb in ACTION_VERBS:
        pattern = r"\b" + re.escape(verb) + r"\b"
        if re.search(pattern, lower):
            analysis.action_verbs.append(verb)

    # Culture / soft signals
    soft_terms = ["cross-functional", "stakeholder management", "mentorship", "fast-paced", "high-velocity", "autonomous"]
    for s in soft_terms:
        if s in lower:
            analysis.culture_signals.append(s)

    return analysis


def check_ats_formatting(cv_text: str) -> list[str]:
    """Check ATS formatting hygiene rules on Markdown CV."""
    issues = []
    if "—" in cv_text:
        issues.append("Found em-dashes (—). ATS parsers prefer commas, colons, or standard hyphens (-).")
    if "•" in cv_text:
        issues.append("Found unicode bullets (•). Standard hyphens (-) or en-dashes (-) ensure cleaner plain-text ATS parsing.")
    if "|" in cv_text and "\n|" in cv_text:
        issues.append("Found Markdown table formatting. Many legacy ATS parsers misread table cell contents.")

    required_sections = ["experience", "education", "core"]
    lower_cv = cv_text.lower()
    for sec in required_sections:
        if sec not in lower_cv:
            issues.append(f"Missing recommended standard section heading: '{sec.upper()}'.")

    # Check for quantified claims
    numbers = re.findall(r"\b\d+[%+kKmMbB]?|\$\d+|\€\d+", cv_text)
    if len(numbers) < 5:
        issues.append(f"Only {len(numbers)} quantified metrics found. Strong ATS/recruiter resumes should include 5+ quantified impact outcomes.")

    return issues


def evaluate_ats_fit(cv_text: str, jd_text: str) -> ATSReport:
    """Evaluate keyword match between CV and JD."""
    jd_analysis = extract_keywords_from_text(jd_text)
    target_keywords = list(dict.fromkeys(jd_analysis.hard_skills + jd_analysis.domain_concepts))

    if not target_keywords:
        # Fallback to general tokenization
        words = re.findall(r"\b[A-Za-z]{3,}\b", jd_text.lower())
        target_keywords = list(set(words[:30]))

    cv_lower = cv_text.lower()
    matched = []
    missing = []

    for kw in target_keywords:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, cv_lower):
            matched.append(kw)
        else:
            missing.append(kw)

    total = len(target_keywords)
    match_score = (len(matched) / total * 100) if total > 0 else 0.0

    formatting_issues = check_ats_formatting(cv_text)

    recommendations = []
    if match_score < 75:
        recommendations.append(f"Match score ({match_score:.1f}%) is below the 80% threshold. Slot missing core terms ({', '.join(missing[:5])}) into Core Expertise or Experience bullets.")
    if missing:
        recommendations.append(f"Incorporate high-priority missing JD terms where truthful: {', '.join(missing[:8])}.")
    if formatting_issues:
        recommendations.append("Resolve ATS formatting warnings to prevent parsing corruption.")

    return ATSReport(
        baseline_match_score=round(match_score, 1),
        total_hard_keywords=total,
        matched_keywords=matched,
        missing_keywords=missing,
        formatting_issues=formatting_issues,
        recommendations=recommendations,
    )


def generate_markdown_report(report: ATSReport, jd_analysis: JDAnalysis) -> str:
    """Format ATS evaluation results into clean Markdown."""
    lines = [
        "# ATS Resume & Job Match Analysis",
        "",
        f"**Target Role:** {jd_analysis.title or 'Target Job'}",
        f"**Seniority Level:** {jd_analysis.seniority}",
        f"**Overall ATS Keyword Match Score:** **{report.baseline_match_score}%** (Target: ≥ 85%)",
        "",
        "---",
        "",
        "## 1. Keyword Coverage Breakdown",
        "",
        f"- **Total Keywords Scanned:** {report.total_hard_keywords}",
        f"- **Keywords Matched:** {len(report.matched_keywords)} ✅",
        f"- **Keywords Missing (Gaps):** {len(report.missing_keywords)} ⚠️",
        "",
        "| Keyword | Status |",
        "|---|---|",
    ]
    for kw in report.matched_keywords:
        lines.append(f"| `{kw}` | ✅ Covered |")
    for kw in report.missing_keywords:
        lines.append(f"| `{kw}` | ⚠️ Gap / Missing |")

    lines.extend([
        "",
        "---",
        "",
        "## 2. ATS Formatting & Hygiene Checks",
        "",
    ])

    if not report.formatting_issues:
        lines.append("✅ No ATS formatting violations detected (Single-column layout, standard headers, clean bullets).")
    else:
        for issue in report.formatting_issues:
            lines.append(f"- ⚠️ {issue}")

    lines.extend([
        "",
        "---",
        "",
        "## 3. Recommended Optimization Steps",
        "",
    ])
    for rec in report.recommendations:
        lines.append(f"1. {rec}")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="ATS CV Keyword Matcher & Optimizer")
    parser.add_argument("--cv", type=Path, required=True, help="Path to candidate Markdown CV")
    parser.add_argument("--jd", type=Path, required=True, help="Path to target Job Description Markdown/Text")
    parser.add_argument("--json", action="store_true", help="Output results as structured JSON")
    args = parser.parse_args()

    cv_content = args.cv.read_text(encoding="utf-8")
    jd_content = args.jd.read_text(encoding="utf-8")

    jd_analysis = extract_keywords_from_text(jd_content)
    report = evaluate_ats_fit(cv_content, jd_content)

    if args.json:
        out = {
            "title": jd_analysis.title,
            "seniority": jd_analysis.seniority,
            "match_score_pct": report.baseline_match_score,
            "total_keywords": report.total_hard_keywords,
            "matched_count": len(report.matched_keywords),
            "missing_count": len(report.missing_keywords),
            "matched_keywords": report.matched_keywords,
            "missing_keywords": report.missing_keywords,
            "formatting_issues": report.formatting_issues,
            "recommendations": report.recommendations,
        }
        print(json.dumps(out, indent=2))
    else:
        print(generate_markdown_report(report, jd_analysis))


if __name__ == "__main__":
    main()


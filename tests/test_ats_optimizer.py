from pathlib import Path
from scripts.ats_optimizer import (
    extract_keywords_from_text,
    check_ats_formatting,
    evaluate_ats_fit,
    generate_markdown_report,
)

SAMPLE_CV = """# ALEX MORGAN

### Staff AI Engineer & Machine Learning Lead | High-Throughput ML Systems & Decision Intelligence

alex.morgan.ai@example.com | +1 (555) 019-2834 | San Francisco, CA | linkedin.com/in/alex-morgan-sample

---

Strategic AI engineering leader with 8+ years designing, scaling, and operating production machine learning systems. Seeking high-velocity leadership opportunities building AI-native infrastructure.

---

## Core Expertise

- High-Throughput Machine Learning Architecture (100k+ QPS, <50ms P99)
- End-to-End MLOps & LLM Orchestration
- Decision Intelligence & Real-Time Risk Modelling
- Distributed Data Systems (Spark, Kafka, Ray, Kubernetes)

---

## Experience

### Apex Financial Technologies, San Francisco, CA - 06/2021 - Present

**Staff Machine Learning Engineer & Team Lead**

- Lead an 8-person engineering team delivering real-time fraud detection and credit risk models across 20M+ accounts.
- Architected a distributed feature store in Python and Ray, reducing latency to 32ms at 120,000 QPS.
- Deployed anomaly detection reducing losses by $14M.

---

## Education

### MIT - 09/2014 - 06/2016
**M.S. in Computer Science**

---

## Technical Skills

**Languages & Tools:** Python, SQL, PyTorch, Docker, Kubernetes, AWS, Kafka, Ray, Triton
"""

SAMPLE_JD = """# Director of Machine Learning

Sentry Financial AI is hiring a Director of Machine Learning.
Requirements:
- Strong experience in Python, PyTorch, SQL, and Ray.
- Proven track record in fraud detection, credit risk, and decision intelligence.
- Hands-on experience with Kubernetes, Kafka, and MLOps pipelines.
- 5+ years of experience leading cross-functional teams and stakeholder management.
"""


def test_extract_keywords():
    analysis = extract_keywords_from_text(SAMPLE_JD)
    assert "director" in analysis.seniority.lower()
    assert "python" in analysis.hard_skills
    assert "pytorch" in analysis.hard_skills
    assert "ray" in analysis.hard_skills
    assert "fraud detection" in analysis.domain_concepts
    assert "cross-functional" in analysis.culture_signals


def test_ats_formatting_checks():
    issues_clean = check_ats_formatting(SAMPLE_CV)
    assert len(issues_clean) == 0

    dirty_cv = "Alex Morgan — Senior Lead • With bullet points\n| Table | Header |\n|---|---|"
    issues_dirty = check_ats_formatting(dirty_cv)
    assert any("em-dashes" in i for i in issues_dirty)
    assert any("unicode bullets" in i for i in issues_dirty)
    assert any("Table" in i or "table" in i for i in issues_dirty)


def test_evaluate_ats_fit():
    report = evaluate_ats_fit(SAMPLE_CV, SAMPLE_JD)
    assert report.baseline_match_score >= 80.0
    assert "python" in report.matched_keywords
    assert "pytorch" in report.matched_keywords
    assert "fraud detection" in report.matched_keywords

    jd_analysis = extract_keywords_from_text(SAMPLE_JD)
    md = generate_markdown_report(report, jd_analysis)
    assert "# ATS Resume & Job Match Analysis" in md
    assert "Keyword Coverage Breakdown" in md


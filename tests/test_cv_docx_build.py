from pathlib import Path
import pytest
from scripts.cv_docx_build import (
    parse_markdown,
    extract_dates,
    validate,
    LADDER,
    Template,
    build_document,
    TEMPLATE_PHOTO,
    TEMPLATE_NOPHOTO,
)

REPO = Path(__file__).resolve().parent.parent
SAMPLE_CV_PATH = REPO / "examples" / "sample_base_cv.md"


def test_extract_dates():
    d1, r1 = extract_dates("06/2021 - Present")
    assert d1 == "06/2021 \u2013 Present"

    d2, r2 = extract_dates("August 2021 – May 2023 | Engineering Lead")
    assert d2 == "08/2021 \u2013 05/2023"
    assert "Engineering Lead" in r2

    d3, r3 = extract_dates("2016 to 2018")
    assert d3 == "2016 \u2013 2018"


def test_parse_markdown():
    cv = parse_markdown(SAMPLE_CV_PATH)
    assert cv.tagline != ""
    assert "Staff AI Engineer" in cv.tagline
    assert len(cv.summary) > 50
    assert len(cv.core) >= 5
    assert len(cv.roles) == 3
    assert cv.roles[0].company == "Apex Financial Technologies"
    assert len(cv.roles[0].bullets) >= 3
    assert len(cv.toolkit) >= 3

    issues = validate(cv)
    assert len(issues) == 0


def test_ladder_definitions():
    assert len(LADDER) == 10
    assert LADDER[0][0].startswith("L0")
    assert LADDER[9][0].startswith("L9")
    assert LADDER[9][1].photo is False


def test_template_loading_and_xml_injection():
    cv = parse_markdown(SAMPLE_CV_PATH)
    tpl = Template(TEMPLATE_PHOTO)
    assert tpl.i_core is not None
    assert tpl.i_exp is not None

    data = build_document(tpl, cv, LADDER[0][1])
    assert len(data) > 1000
    assert data.startswith(b"PK")  # Valid zip archive for docx

    tpl_no = Template(TEMPLATE_NOPHOTO)
    data_no = build_document(tpl_no, cv, LADDER[9][1])
    assert len(data_no) > 1000
    assert data_no.startswith(b"PK")


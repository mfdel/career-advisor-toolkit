from pathlib import Path
import zipfile
import pytest

from scripts.fix_cv_docx_page_top import patch
from scripts.cv_docx_build import TEMPLATE_PHOTO


def test_patch_template_top_margin(tmp_path: Path):
    dst = tmp_path / "patched_template.docx"
    stats = patch(TEMPLATE_PHOTO, dst, top_twips=-100)

    assert stats["sections"] >= 1
    assert dst.exists()

    with zipfile.ZipFile(dst) as z:
        doc_xml = z.read("word/document.xml")
        assert b'w:top="-100"' in doc_xml


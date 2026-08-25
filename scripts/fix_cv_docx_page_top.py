#!/usr/bin/env python3
"""Permanently fix the 'content shifts down / spills to page 2' bug in the CV template.

Two independent causes patched here:
1. Empty header parts: Word repairs `<w:hdr/>` on every open by inserting an 11pt paragraph.
   Fix: write one explicit minimal paragraph (1pt font, 1-twip line, zero spacing).
2. Top margin exactly 0: Word clamps zero top margin to printer minimums (~24.5pt).
   Fix: set `w:pgMar w:top` to a small negative number (e.g. -100 twips).
"""

import argparse
import re
import shutil
import zipfile
from pathlib import Path

HEADER_PART = re.compile(r"word/header\d+\.xml$")

NS = (
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
)

MINIMAL_HEADER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f"<w:hdr {NS}><w:p><w:pPr>"
    '<w:spacing w:before="0" w:after="0" w:line="1" w:lineRule="exact"/>'
    '<w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr>'
    "</w:pPr></w:p></w:hdr>"
)

PGMAR_TOP = re.compile(rb'(<w:pgMar\b[^>]*?\bw:top=")(-?\d+)(")')


def patch(src: Path, dst: Path, top_twips: int = -100) -> dict:
    """Patch header parts and negative top margin in docx archive."""
    stats = {"headers": 0, "sections": 0}
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if HEADER_PART.match(item.filename):
                data = MINIMAL_HEADER.encode("utf-8")
                stats["headers"] += 1
            elif item.filename == "word/document.xml":
                data, n = PGMAR_TOP.subn(
                    lambda m: m.group(1) + str(top_twips).encode() + m.group(3), data
                )
                stats["sections"] = n
            zout.writestr(item, data)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docx", type=Path, help="Input DOCX template file")
    ap.add_argument("-o", "--out", type=Path, help="Output path (default: <name>_fixed.docx)")
    ap.add_argument("--in-place", action="store_true", help="Overwrite input; keeps .bak copy")
    ap.add_argument(
        "--top",
        type=int,
        default=-100,
        help="w:pgMar w:top in twips. Must be negative (default: -100)",
    )
    args = ap.parse_args()

    if args.top >= 0:
        ap.error("--top must be negative to bypass the printer margin clamp")

    src = args.docx
    if args.in_place:
        backup = src.with_suffix(src.suffix + ".bak")
        shutil.copy2(src, backup)
        tmp = src.with_suffix(".patching.docx")
        stats = patch(backup, tmp, args.top)
        tmp.replace(src)
        out = src
        print(f"backup: {backup}")
    else:
        out = args.out or src.with_name(src.stem + "_fixed.docx")
        stats = patch(src, out, args.top)

    print(f"patched {stats['headers']} header part(s), {stats['sections']} section(s) -> top={args.top} twips")
    print(f"wrote: {out}")


if __name__ == "__main__":
    main()


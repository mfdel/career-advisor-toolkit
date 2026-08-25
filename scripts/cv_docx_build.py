#!/usr/bin/env python3
"""Build a one-page Word CV (and PDF) from an ATS-optimised Markdown CV.

Injects a Markdown CV into the designed Word template, then walks an ordered
ladder of formatting levers until the document fits on exactly one page —
re-exporting through Microsoft Word and measuring the real PDF at each step.

The ladder is ordered by how much it costs visually. The first level that fits
wins, so the result is always the least-aggressive formatting that gets to one page.
Dropping the profile photo (L9) is the last lever before giving up.

Usage:
    python scripts/cv_docx_build.py examples/sample_base_cv.md
    python scripts/cv_docx_build.py CV.md --out-dir ./output --name "Alex_Morgan"
    python scripts/cv_docx_build.py CV.md --dry-run          # build docx only, skip Word/tuning
    python scripts/cv_docx_build.py CV.md --max-level 5      # refuse the harsher levers
"""

from __future__ import annotations

import argparse
import copy
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field, replace
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO / "templates"
TEMPLATE_PHOTO = TEMPLATES_DIR / "cv_template_photo.docx"
TEMPLATE_NOPHOTO = TEMPLATES_DIR / "cv_template_nophoto.docx"
EXPORT_SCRIPT = REPO / "scripts" / "word_export.applescript"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
PAGE_HEIGHT_PT = 842.0

try:
    from lxml import etree
except ImportError:  # pragma: no cover
    sys.exit("lxml is required: uv pip install lxml")


# --------------------------------------------------------------------------------------
# Markdown parsing
# --------------------------------------------------------------------------------------

@dataclass
class Role:
    dates: str = ""
    company: str = ""
    location: str = ""
    title: str = ""
    subtitle: str = ""
    bullets: list[str] = field(default_factory=list)


@dataclass
class CV:
    tagline: str = ""
    summary: str = ""
    core: list[str] = field(default_factory=list)
    roles: list[Role] = field(default_factory=list)
    toolkit: list[tuple[str, str]] = field(default_factory=list)


MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

_MONTH_NAMES = (r"(?:January|February|March|April|May|June|July|August|September|October|"
                r"November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)")
_POINT = rf"(?:\d{{1,2}}/\d{{4}}|{_MONTH_NAMES}\.?\s+\d{{4}}|\d{{4}})"
DATE_RE = re.compile(rf"({_POINT})\s*(?:[-–—]|to)\s*(Present|Current|Now|{_POINT})",
                     re.IGNORECASE)


def _clean(text: str) -> str:
    """Strip Markdown emphasis and links down to plain text."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text.replace("\u2014", ",").strip()


def _normalise_point(point: str) -> str:
    """`August 2021` / `08/2021` / `2021` -> `08/2021` (or `Present`)."""
    point = point.strip().rstrip(".")
    if point.lower() in ("present", "current", "now"):
        return "Present"
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", point)
    if m:
        return f"{int(m.group(1)):02d}/{m.group(2)}"
    m = re.fullmatch(rf"({_MONTH_NAMES})\.?\s+(\d{{4}})", point, re.IGNORECASE)
    if m:
        return f"{MONTHS[m.group(1)[:3].lower()]:02d}/{m.group(2)}"
    return point


def extract_dates(text: str) -> tuple[str, str]:
    """Pull a date range out of text. Returns (normalised range, text without it)."""
    m = DATE_RE.search(text)
    if not m:
        return "", text
    dates = f"{_normalise_point(m.group(1))} \u2013 {_normalise_point(m.group(2))}"
    rest = (text[: m.start()] + " " + text[m.end():])
    rest = re.sub(r"\s*[|,\u2013\u2014-]\s*$", "", rest.strip())
    rest = re.sub(r"^\s*[|,\u2013\u2014-]\s*", "", rest)
    rest = re.sub(r"\s{2,}", " ", rest).strip(" ,|")
    return dates, rest


def _split_role_heading(heading: str) -> tuple[str, str, str]:
    """`### Company, Location | 08/2021 - Present` -> (company, location, dates)."""
    dates, left = extract_dates(heading)
    left = left.replace("|", ",")
    parts = [x.strip() for x in left.split(",") if x.strip()]
    if not parts:
        return "", "", dates
    company = parts[0]
    location = ", ".join(parts[1:])
    return company, location, dates


def _split_title(title: str) -> tuple[str, str]:
    """`Staff Engineer, Platform` / `Senior DS (fintech)` -> (title, subtitle)."""
    title = title.strip()
    m = re.fullmatch(r"(.+?)\s*\((.+)\)", title)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    if "," in title:
        head, tail = title.split(",", 1)
        return head.strip(), tail.strip()
    return title, ""


def parse_markdown(path: Path) -> CV:
    """Parse Markdown CV into structured CV dataclass."""
    lines = path.read_text(encoding="utf-8").splitlines()
    cv = CV()
    section = "head"
    role: Role | None = None
    summary_parts: list[str] = []
    seen_contact = False

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()

        if stripped.startswith("# "):
            if section != "head":
                section = "other"
            continue
        if stripped in ("---", "***", "___"):
            continue

        if stripped.startswith("## "):
            head = stripped[3:].strip().lower()
            if head.startswith("core"):
                section = "core"
            elif head.startswith("experience") or head.startswith("professional"):
                section = "experience"
            elif head.startswith("education"):
                section = "education"
            elif "skill" in head or "toolkit" in head or "technical" in head:
                section = "toolkit"
            else:
                section = "other"
            continue

        if stripped.startswith("### "):
            body = stripped[4:].strip()
            if section == "experience":
                if role is not None:
                    cv.roles.append(role)
                company, location, dates = _split_role_heading(_clean(body))
                role = Role(dates=dates, company=company, location=location)
            elif section == "head" and not cv.tagline:
                cv.tagline = _clean(body)
            continue

        if not stripped:
            continue

        if section == "head":
            if "@" in stripped and "|" in stripped:
                seen_contact = True
                continue
            if seen_contact:
                summary_parts.append(_clean(stripped))
            continue

        if section == "core":
            if stripped.startswith(("-", "*", "•")):
                cv.core.append(_clean(stripped.lstrip("-*• ").strip()))
            continue

        if section == "experience" and role is not None:
            if stripped.startswith(("-", "*")) and not stripped.startswith("**"):
                role.bullets.append(_clean(stripped.lstrip("-* ").strip()))
            elif stripped.startswith("**"):
                m = re.match(r"\*\*(.+?)\*\*\s*(.*)", stripped)
                if m:
                    title = _clean(m.group(1))
                    found, title = extract_dates(title)
                    if found and not role.dates:
                        role.dates = found
                    subtitle = _clean(m.group(2)).strip("()").strip()
                    found2, subtitle = extract_dates(subtitle)
                    if found2 and not role.dates:
                        role.dates = found2
                    title, inferred = _split_title(title.strip(" |,"))
                    role.title = title
                    role.subtitle = (subtitle.strip(" |,()") or inferred)
            continue

        if section == "toolkit":
            m = re.match(r"[-*]?\s*\*\*(.+?):?\*\*:?\s*(.*)", stripped)
            if m:
                label, value = _clean(m.group(1)).rstrip(":"), _clean(m.group(2))
            elif ":" in stripped:
                head_, value = stripped.split(":", 1)
                label, value = _clean(head_.lstrip("-* ")), _clean(value)
            else:
                continue
            if label and value and len(label) <= 40:
                cv.toolkit.append((label, value))
            continue

    if role is not None:
        cv.roles.append(role)
    cv.summary = " ".join(summary_parts).strip()
    return cv


def validate(cv: CV) -> list[str]:
    """Sanity check parsed CV dataclass."""
    issues: list[str] = []
    if not cv.tagline:
        issues.append("no tagline (### line under name) — template tagline kept")
    if len(cv.summary) < 100:
        issues.append(f"summary is only {len(cv.summary)} chars — template summary may be kept")
    if not cv.core:
        issues.append("no '## Core Expertise' section — template bullets kept")
    if not cv.toolkit:
        issues.append("no '## Technical Skills' section — template toolkit kept")
    if len(cv.roles) < 3:
        issues.append(f"only {len(cv.roles)} roles parsed — expected 3-4")
    for role in cv.roles:
        if not role.dates:
            issues.append(f"no dates found for {role.company or '(unnamed role)'}")
        if not role.bullets:
            issues.append(f"no bullets for {role.company or '(unnamed role)'}")
    return issues


# --------------------------------------------------------------------------------------
# Formatting levers
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Settings:
    """One rung of the ladder. Sizes in half-points, spacing in twips."""

    summary_sz: int = 20       # banner summary — 10 pt
    body_sz: int = 18          # experience bullets — 9 pt
    core_sz: int = 18          # core expertise bullets — 9 pt
    toolkit_sz: int = 16       # toolkit lines — 8 pt
    bullet_before: int = 60    # space above each experience bullet
    role_before: int | None = None     # space above each role after the first
    heading_before: int | None = None  # space above major section headings
    line: int = 276            # 1.15 line spacing on headers
    contact_before: int | None = None
    photo: bool = True

    def label(self) -> str:
        bits = [
            f"summary {self.summary_sz / 2:g}pt",
            f"body {self.body_sz / 2:g}pt",
            f"core {self.core_sz / 2:g}pt",
            f"toolkit {self.toolkit_sz / 2:g}pt",
            f"bullet-gap {self.bullet_before / 20:g}pt",
            f"line {self.line / 240:.2f}x",
        ]
        if self.role_before is not None:
            bits.append(f"role-gap {self.role_before / 20:g}pt")
        if self.heading_before is not None:
            bits.append(f"heading-gap {self.heading_before / 20:g}pt")
        if self.contact_before is not None:
            bits.append(f"contact-gap {self.contact_before / 20:g}pt")
        if not self.photo:
            bits.append("NO PHOTO")
        return ", ".join(bits)


BASE = Settings()

#: Ordered least-damaging first. The first rung that fits on one page wins.
LADDER: list[tuple[str, Settings]] = [
    ("L0  template defaults",        BASE),
    ("L1  close bullet gaps",        replace(BASE, bullet_before=0)),
    ("L2  tighten role gaps",        replace(BASE, bullet_before=0, role_before=60)),
    ("L3  core expertise 8.5pt",     replace(BASE, bullet_before=0, role_before=60, core_sz=17)),
    ("L4  tighten section headings", replace(BASE, bullet_before=0, role_before=60, core_sz=17, heading_before=120)),
    ("L5  body bullets 8.5pt",       replace(BASE, bullet_before=0, role_before=60, core_sz=17, heading_before=120, body_sz=17)),
    ("L6  core expertise 8pt",       replace(BASE, bullet_before=0, role_before=60, core_sz=16, heading_before=120, body_sz=17)),
    ("L7  line spacing 1.10",        replace(BASE, bullet_before=0, role_before=60, core_sz=16, heading_before=120, body_sz=17, line=264)),
    ("L8  body bullets 8pt",         replace(BASE, bullet_before=0, role_before=60, core_sz=16, heading_before=120, body_sz=16, line=264)),
    ("L9  drop profile photo",       replace(BASE, bullet_before=0, role_before=60, core_sz=17, heading_before=120, body_sz=17, photo=False)),
]


# --------------------------------------------------------------------------------------
# DOCX Surgery
# --------------------------------------------------------------------------------------

def _text_of(p) -> str:
    return "".join(t.text or "" for t in p.iter(W + "t"))


def _runs(p) -> list:
    return list(p.findall(W + "r"))


def _set_segments(p, segments: list[tuple[str, object]]) -> None:
    """Replace paragraph runs with formatted text segments."""
    for r in _runs(p):
        p.remove(r)
    for text, rpr in segments:
        r = etree.SubElement(p, W + "r")
        if rpr is not None:
            r.append(copy.deepcopy(rpr))
        t = etree.SubElement(r, W + "t")
        t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def _rpr_of(p, index: int = 0, bold: bool | None = None):
    """Retrieve run properties prototype."""
    for i, r in enumerate(_runs(p)):
        rpr = r.find(W + "rPr")
        if rpr is None:
            continue
        if bold is not None:
            is_bold = rpr.find(W + "b") is not None
            if is_bold != bold:
                continue
            return rpr
        if i >= index:
            return rpr
    return None


def _set_sz(p, half_points: int) -> None:
    """Force run font sizes in half-points."""
    for holder in [p.find(W + "pPr/" + W + "rPr")] + [r.find(W + "rPr") for r in _runs(p)]:
        if holder is None:
            continue
        for tag in ("sz", "szCs"):
            el = holder.find(W + tag)
            if el is None:
                el = etree.SubElement(holder, W + tag)
            el.set(W + "val", str(half_points))


def _set_spacing(p, **attrs) -> None:
    pPr = p.find(W + "pPr")
    if pPr is None:
        pPr = etree.Element(W + "pPr")
        p.insert(0, pPr)
    sp = pPr.find(W + "spacing")
    if sp is None:
        sp = etree.SubElement(pPr, W + "spacing")
    for key, value in attrs.items():
        if value is None:
            continue
        sp.set(W + key, str(value))


def _reduce_before(p, twips: int) -> None:
    """Lower paragraph space-before to twips without ever raising it."""
    pPr = p.find(W + "pPr")
    current = 0
    if pPr is not None:
        sp = pPr.find(W + "spacing")
        if sp is not None and sp.get(W + "before") is not None:
            current = int(sp.get(W + "before"))
    if current > twips:
        _set_spacing(p, before=twips)


def _is_bullet(p) -> bool:
    return p.find(W + "pPr/" + W + "numPr") is not None


class Template:
    """Locates editable regions of the designed Word template."""

    def __init__(self, path: Path):
        self.path = path
        with zipfile.ZipFile(path) as z:
            self.parts = {n: z.read(n) for n in z.namelist()}
        self.root = etree.fromstring(self.parts["word/document.xml"])
        self.body = self.root.find(W + "body")
        self.paras = [p for p in self.body.iter(W + "p")]
        self._locate()

    def _index_of(self, predicate) -> int:
        for i, p in enumerate(self.paras):
            if predicate(_text_of(p).strip()):
                return i
        raise LookupError("template anchor not found")

    def _locate(self) -> None:
        self.i_core = self._index_of(lambda t: t.upper().startswith("CORE EXPERTISE"))
        self.i_exp = self._index_of(lambda t: t.upper().startswith("EXPERIENCE"))
        self.i_edu = self._index_of(lambda t: t.upper().startswith("EDUCATION"))
        self.i_tool = self._index_of(lambda t: t.upper().startswith("TECHNICAL"))

        self.i_contact = self._index_of(lambda t: "@" in t)
        head = [i for i in range(self.i_contact) if _text_of(self.paras[i]).strip()]
        self.i_tagline = head[1]
        self.i_summary = head[2]

        self.core_bullets = [
            i for i in range(self.i_core + 1, self.i_exp)
            if _is_bullet(self.paras[i]) and _text_of(self.paras[i]).strip()
        ]
        self.toolkit_lines = [
            i for i in range(self.i_tool + 1, len(self.paras))
            if _text_of(self.paras[i]).strip()
        ]

        self.role_blocks: list[dict] = []
        current: dict | None = None
        for i in range(self.i_exp + 1, self.i_edu):
            text = _text_of(self.paras[i]).strip()
            if not text:
                continue
            if _is_bullet(self.paras[i]):
                if current is not None:
                    current["bullets"].append(i)
            elif DATE_RE.search(text):
                current = {"header": i, "title": None, "bullets": []}
                self.role_blocks.append(current)
            elif current is not None and current["title"] is None:
                current["title"] = i

        if not self.role_blocks:
            raise LookupError("no role blocks found in template")

        self.anchors = {
            "core": self.paras[self.i_core],
            "exp": self.paras[self.i_exp],
            "edu": self.paras[self.i_edu],
            "tool": self.paras[self.i_tool],
            "contact": self.paras[self.i_contact],
            "tagline": self.paras[self.i_tagline],
            "summary": self.paras[self.i_summary],
        }
        self.role_anchors = [
            (self.paras[b["header"]],
             self.paras[b["title"]] if b["title"] is not None else None)
            for b in self.role_blocks
        ]

    def refresh(self) -> None:
        self.paras = [p for p in self.body.iter(W + "p")]
        pos = {id(p): i for i, p in enumerate(self.paras)}

        self.i_core = pos[id(self.anchors["core"])]
        self.i_exp = pos[id(self.anchors["exp"])]
        self.i_edu = pos[id(self.anchors["edu"])]
        self.i_tool = pos[id(self.anchors["tool"])]
        self.i_contact = pos[id(self.anchors["contact"])]
        self.i_tagline = pos[id(self.anchors["tagline"])]
        self.i_summary = pos[id(self.anchors["summary"])]

        self.core_bullets = [
            i for i in range(self.i_core + 1, self.i_exp)
            if _is_bullet(self.paras[i]) and _text_of(self.paras[i]).strip()
        ]
        self.toolkit_lines = [
            i for i in range(self.i_tool + 1, len(self.paras))
            if _text_of(self.paras[i]).strip()
        ]

        surviving = sorted(
            (pos[id(header)], None if title is None or id(title) not in pos else pos[id(title)])
            for header, title in self.role_anchors if id(header) in pos
        )
        self.role_blocks = []
        for n, (header, title) in enumerate(surviving):
            stop = surviving[n + 1][0] if n + 1 < len(surviving) else self.i_edu
            self.role_blocks.append({
                "header": header,
                "title": title,
                "bullets": [i for i in range(header + 1, stop)
                            if _is_bullet(self.paras[i]) and _text_of(self.paras[i]).strip()],
            })

    @property
    def contact_before(self) -> int:
        sp = self.paras[self.i_contact].find(W + "pPr/" + W + "spacing")
        return int(sp.get(W + "before")) if sp is not None and sp.get(W + "before") else 0

    @property
    def proto_core(self):
        return self.paras[self.core_bullets[0]]

    @property
    def proto_bullet(self):
        return self.paras[self.role_blocks[0]["bullets"][0]]

    @property
    def proto_header(self):
        return self.paras[self.role_blocks[0]["header"]]

    @property
    def proto_title(self):
        return self.paras[self.role_blocks[0]["title"]]

    @property
    def proto_toolkit(self):
        return self.paras[self.toolkit_lines[0]]


def _replace_list(existing: list, prototype, items: list, render) -> None:
    if not existing or not items:
        return
    for i, item in enumerate(items):
        if i < len(existing):
            render(existing[i], item)
        else:
            clone = copy.deepcopy(prototype)
            existing[i - 1].addnext(clone)
            existing.append(clone)
            render(clone, item)
    for p in existing[len(items):]:
        p.getparent().remove(p)


def _apply_settings(tpl: Template, s: Settings) -> None:
    tpl.refresh()
    paras = tpl.paras

    _set_sz(paras[tpl.i_summary], s.summary_sz)

    if s.contact_before is not None:
        _set_spacing(paras[tpl.i_contact], before=max(0, s.contact_before))

    for i in tpl.core_bullets:
        _set_sz(paras[i], s.core_sz)

    for n, block in enumerate(tpl.role_blocks):
        for i in block["bullets"]:
            p = paras[i]
            _set_sz(p, s.body_sz)
            _reduce_before(p, s.bullet_before)
        header = paras[block["header"]]
        _set_spacing(header, line=s.line, lineRule="auto")
        if n > 0 and s.role_before is not None:
            _reduce_before(header, s.role_before)
        if block["title"] is not None:
            _set_spacing(paras[block["title"]], line=s.line, lineRule="auto")

    for i in tpl.toolkit_lines:
        _set_sz(paras[i], s.toolkit_sz)

    if s.heading_before is not None:
        for i in (tpl.i_core, tpl.i_exp, tpl.i_edu, tpl.i_tool):
            _reduce_before(paras[i], s.heading_before)


def _zip_bytes(parts: dict[str, bytes]) -> bytes:
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return buf.getvalue()


def build_document(template: Template, cv: CV, settings: Settings) -> bytes:
    """Inject parsed CV data into DOCX template XML and apply formatting settings."""
    tpl = Template(template.path)
    paras = tpl.paras

    if cv.tagline:
        p = paras[tpl.i_tagline]
        _set_segments(p, [(cv.tagline, _rpr_of(p))])
    if cv.summary:
        p = paras[tpl.i_summary]
        _set_segments(p, [(cv.summary, _rpr_of(p))])

    proto = copy.deepcopy(tpl.proto_core)
    existing = [paras[i] for i in tpl.core_bullets]
    _replace_list(existing, proto, cv.core, lambda p, item: _set_segments(p, [(item, _rpr_of(proto))]))

    proto_header = copy.deepcopy(tpl.proto_header)
    proto_title = copy.deepcopy(tpl.proto_title)
    proto_bullet = copy.deepcopy(tpl.proto_bullet)

    header_rprs = [r.find(W + "rPr") for r in _runs(proto_header)]
    r_dates = header_rprs[0] if header_rprs else None
    r_company = next((r for r in header_rprs if r is not None and
                      (r.find(W + "rFonts") is not None and
                       (r.find(W + "rFonts").get(W + "ascii") or "").endswith("Medium"))), r_dates)
    r_tail = header_rprs[-1] if header_rprs else None
    t_bold = _rpr_of(proto_title, bold=True)
    t_plain = _rpr_of(proto_title, bold=False)

    blocks = tpl.role_blocks
    for block, role in zip(blocks, cv.roles):
        hp = paras[block["header"]]
        tail = f", {role.location}" if role.location else ""
        _set_segments(hp, [
            (role.dates, r_dates),
            ("   ", r_dates),
            (role.company, r_company),
            (tail, r_tail),
        ])
        if block["title"] is not None:
            tp = paras[block["title"]]
            segs = [(role.title, t_bold)]
            if role.subtitle:
                segs.append((f" at {role.subtitle}", t_plain))
            _set_segments(tp, segs)
        existing = [paras[i] for i in block["bullets"]]
        _replace_list(existing, proto_bullet, role.bullets,
                      lambda p, item: _set_segments(p, [(item, _rpr_of(proto_bullet))]))

    for block in blocks[len(cv.roles):]:
        for idx in [block["header"], block["title"]] + block["bullets"]:
            if idx is None:
                continue
            p = paras[idx]
            if p.getparent() is not None:
                p.getparent().remove(p)

    proto_tool = copy.deepcopy(tpl.proto_toolkit)
    tool_bold = _rpr_of(proto_tool, bold=True)
    tool_plain = _rpr_of(proto_tool, bold=False)
    if tool_plain is None:
        tool_plain = tool_bold
    existing = [paras[i] for i in tpl.toolkit_lines]
    _replace_list(existing, proto_tool, cv.toolkit,
                  lambda p, item: _set_segments(p, [(f"{item[0]}:", tool_bold), (f" {item[1]}", tool_plain)]))

    _apply_settings(tpl, settings)

    parts = dict(tpl.parts)
    parts["word/document.xml"] = etree.tostring(
        tpl.root, xml_declaration=True, encoding="UTF-8", standalone=True
    )
    return _zip_bytes(parts)


# --------------------------------------------------------------------------------------
# PDF Export & Measurement
# --------------------------------------------------------------------------------------

def export_pdf(docx: Path, pdf: Path) -> None:
    """Export DOCX to PDF via AppleScript / MS Word."""
    if pdf.exists():
        pdf.unlink()
    result = subprocess.run(
        ["osascript", str(EXPORT_SCRIPT), str(docx.resolve()), str(pdf.resolve())],
        capture_output=True, text=True,
    )
    if not pdf.exists():
        raise RuntimeError(f"Word export failed: {result.stderr.strip() or result.stdout.strip()}")


STRIP_TOP_PT = 116.15
STRIP_CLEARANCE_PT = 1.0
CONTACT_TARGET_PT = 98.34
SUMMARY_FLOOR_SZ = 16


def measure(pdf: Path) -> tuple[int, float, float, float]:
    """Measure PDF metrics: (page count, fill %, contact distance, summary bottom)."""
    import fitz

    doc = fitz.open(pdf)
    last = doc[-1]
    blocks = [b for b in last.get_text("blocks") if b[4].strip()]
    bottom = max((b[3] for b in blocks), default=0.0)

    first = doc[0]
    images = [first.get_image_bbox(i) for i in first.get_images(full=True)]
    art_top = min((r.y0 for r in images), default=0.0)
    contacts = [b for b in first.get_text("blocks") if "@" in b[4]]
    contact_top = contacts[0][1] if contacts else 0.0
    header = (contact_top - art_top) if contacts else 0.0

    summary_bottom = max(
        (line["bbox"][3]
         for block in first.get_text("dict")["blocks"] if block["type"] == 0
         for line in block["lines"]
         if line["bbox"][3] <= contact_top + 0.5
         and "".join(s["text"] for s in line["spans"]).strip()),
        default=0.0,
    )

    return doc.page_count, bottom / PAGE_HEIGHT_PT * 100, header, summary_bottom


# --------------------------------------------------------------------------------------
# Main Tuning Loop
# --------------------------------------------------------------------------------------

def run(md_path: Path, out_dir: Path, name: str, max_level: int, dry_run: bool) -> int:
    cv = parse_markdown(md_path)
    print(f"parsed: tagline={bool(cv.tagline)} summary={len(cv.summary)}ch "
          f"core={len(cv.core)} roles={len(cv.roles)} toolkit={len(cv.toolkit)}")
    for role in cv.roles:
        print(f"   {role.dates:<20} {role.company:<32} {len(role.bullets)} bullets")

    for warning in validate(cv):
        print(f"   warning: {warning}")

    body_chars = len(cv.summary) + sum(len(b) for b in cv.core) + \
        sum(len(b) for r in cv.roles for b in r.bullets) + \
        sum(len(a) + len(b) for a, b in cv.toolkit)
    print(f"body characters: {body_chars} (one-page ceiling is roughly 5,000)")

    out_dir.mkdir(parents=True, exist_ok=True)
    docx_out = out_dir / f"Resume_{name}.docx"
    pdf_out = out_dir / f"Resume_{name}.pdf"

    tpl_photo = Template(TEMPLATE_PHOTO)
    tpl_nophoto = Template(TEMPLATE_NOPHOTO)

    if dry_run:
        data = build_document(tpl_photo, cv, LADDER[0][1])
        docx_out.write_bytes(data)
        print(f"dry run — wrote {docx_out} at {LADDER[0][0]}")
        return 0

    work_dir = out_dir / ".cv_build"
    work_dir.mkdir(exist_ok=True)
    work_docx = work_dir / "candidate.docx"
    work_pdf = work_dir / "candidate.pdf"
    best: tuple[str, Settings, int, float] | None = None
    summary_sz = BASE.summary_sz
    contact_before: int | None = None
    ceiling = STRIP_TOP_PT - STRIP_CLEARANCE_PT

    for level, (label, settings) in enumerate(LADDER):
        if level > max_level:
            break
        tpl = tpl_photo if settings.photo else tpl_nophoto

        for _ in range(12):
            settings = replace(settings, summary_sz=summary_sz, contact_before=contact_before)
            work_docx.write_bytes(build_document(tpl, cv, settings))
            try:
                export_pdf(work_docx, work_pdf)
                pages, fill, header, summary_bottom = measure(work_pdf)
            except Exception as e:
                print(f"Export/measure error: {e}. Falling back to dry run output.")
                shutil.copy2(work_docx, docx_out)
                return 0

            if summary_bottom > ceiling and summary_sz > SUMMARY_FLOOR_SZ:
                summary_sz -= 1
                contact_before = None
                print(f"    summary overflows banner — retry at {summary_sz / 2:g}pt")
                continue

            drift = CONTACT_TARGET_PT - header
            if contact_before is None or abs(drift) > 0.3:
                base = contact_before if contact_before is not None else tpl.contact_before
                nudged = max(0, base + round(drift * 20))
                if nudged == contact_before:
                    break
                contact_before = nudged
                print(f"    contact line {abs(drift):.1f}pt {'high' if drift > 0 else 'low'} — gap to {contact_before / 20:g}pt")
                continue
            break

        flag = "FITS" if pages == 1 else f"{pages} pages"
        note = "" if summary_bottom <= ceiling else "  BANNER OVERFLOW"
        print(f"{label:<32} {flag:<10} fill {fill:5.1f}%   [{settings.label()}]{note}")
        if pages == 1:
            best = (label, settings, pages, fill)
            shutil.copy2(work_docx, docx_out)
            shutil.copy2(work_pdf, pdf_out)
            break

    if best is None:
        print("\nNo lever combination fits on one page.")
        print("Regenerate a shorter CV (trim Core Expertise to 6 items, cap main role at 5 bullets, shorten summary).")
        return 1

    label, settings, _, fill = best
    print(f"\nfits on one page at {label.strip()} — {fill:.1f}% vertical fill")
    print(f"docx: {docx_out}")
    print(f"pdf:  {pdf_out}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown", type=Path, help="ATS-optimised CV in Markdown")
    ap.add_argument("--out-dir", type=Path, default=REPO / "output")
    ap.add_argument("--name", help="suffix for output filename (default: derived from markdown stem)")
    ap.add_argument("--max-level", type=int, default=len(LADDER) - 1, help="highest ladder level to try")
    ap.add_argument("--dry-run", action="store_true", help="build docx at level 0 only; skip Word and tuning loop")
    args = ap.parse_args()

    name = args.name or args.markdown.stem
    sys.exit(run(args.markdown, args.out_dir, name, args.max_level, args.dry_run))


if __name__ == "__main__":
    main()


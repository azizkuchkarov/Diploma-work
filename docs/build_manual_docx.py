"""Builds docs/DriverGuard_User_Manual.docx from docs/USER_MANUAL.md.

Mermaid diagrams (rendered by GitHub) are replaced with PNG figures for Word.
Usage (from the docs folder):  ../code/.venv/bin/python build_manual_docx.py
Requires pandoc and python-docx.
"""
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
SRC = HERE / "USER_MANUAL.md"
OUT = HERE / "DriverGuard_User_Manual.docx"

FONT, MONO = "Calibri", "Menlo"
ACCENT = RGBColor(0x1C, 0x5C, 0xAB)
INK = RGBColor(0x1F, 0x23, 0x28)
MUTED = RGBColor(0x5F, 0x63, 0x68)
HEADER_FILL, CODE_FILL, BORDER = "E3EEFB", "F3F4F6", "C9CED6"

FIGURES = {
    "flowchart": ("../thesis/figures/fig2_1_architecture.png", "System architecture"),
    "erDiagram": ("figures/er_diagram.png", "Tables of the SQLite database dms.sqlite3"),
}


def prepare_markdown() -> str:
    s = SRC.read_text()
    # The title block and the hand-written contents are replaced by the cover page and Word's own TOC
    s = s[s.index("## 1. Overview"):]

    def mermaid(m):
        kind = m.group(1).split()[0]
        path, caption = FIGURES[kind]
        return f"![{caption}]({path})"
    s = re.sub(r"```mermaid\n(.*?)```", mermaid, s, flags=re.S)
    s = re.sub(r"^---\s*$", "", s, flags=re.M)
    # "## 1. Overview" -> top-level heading in Word
    s = re.sub(r"^(#{2,4}) ", lambda m: "#" * (len(m.group(1)) - 1) + " ", s, flags=re.M)
    return s


# ------------------------------------------------------------------ styles
def font(style, size=None, bold=None, color=INK, name=FONT, italic=None):
    style.font.name = name
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        rf.attrib.pop(qn(a), None)
    if size: style.font.size = Pt(size)
    if bold is not None: style.font.bold = bold
    if italic is not None: style.font.italic = italic
    if color is not None: style.font.color.rgb = color


def spacing(style, before=0, after=6, line=1.15, align=None, keep=None, page_break=None, indent=None):
    pf = style.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), line
    if align is not None: pf.alignment = align
    if keep is not None: pf.keep_with_next = keep
    if page_break is not None: pf.page_break_before = page_break
    if indent is not None: pf.first_line_indent = Cm(indent)


def shade(el, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    el.append(shd)


def build_reference(path: Path):
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    doc = Document(path)
    st = doc.styles
    names = [s.name for s in st]
    for n in ("Normal", "Body Text", "First Paragraph", "Compact"):
        font(st[n], 11); spacing(st[n], 0, 6, 1.2, WD_ALIGN_PARAGRAPH.LEFT, indent=0)
    font(st["Heading 1"], 18, True, ACCENT); spacing(st["Heading 1"], 0, 10, 1.1, keep=True, page_break=True)
    font(st["Heading 2"], 13.5, True, ACCENT); spacing(st["Heading 2"], 16, 6, 1.1, keep=True)
    font(st["Heading 3"], 11.5, True, INK); spacing(st["Heading 3"], 12, 4, 1.1, keep=True)
    for n in ("Image Caption", "Table Caption"):
        if n in names:
            font(st[n], 9.5, False, MUTED, italic=True); spacing(st[n], 2, 12, 1.0, WD_ALIGN_PARAGRAPH.CENTER)
    for n in ("Figure", "Captioned Figure"):
        if n in names:
            spacing(st[n], 6, 0, 1.0, WD_ALIGN_PARAGRAPH.CENTER, keep=True)
    if "Source Code" not in names:
        st.add_style("Source Code", WD_STYLE_TYPE.PARAGRAPH)
    code = st["Source Code"]
    font(code, 8.5, name=MONO); spacing(code, 4, 8, 1.0, WD_ALIGN_PARAGRAPH.LEFT, indent=0)
    shade(code.element.get_or_add_pPr(), CODE_FILL)
    if "Verbatim Char" in names:
        font(st["Verbatim Char"], 9, name=MONO, color=RGBColor(0x8A, 0x1F, 0x4A))
    if "Hyperlink" in names:
        st["Hyperlink"].font.color.rgb = ACCENT
    if "TOC Heading" in names:
        font(st["TOC Heading"], 18, True, ACCENT)
    doc.save(path)


# ------------------------------------------------------------------ post-processing
def style_tables(doc):
    for t in doc.tables:
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        pr = t._tbl.tblPr
        for tag in ("w:tblBorders", "w:tblW", "w:tblLayout"):
            old = pr.find(qn(tag))
            if old is not None: pr.remove(old)
        w = OxmlElement("w:tblW"); w.set(qn("w:type"), "pct"); w.set(qn("w:w"), "5000"); pr.append(w)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b = OxmlElement(f"w:{edge}")
            b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "4"); b.set(qn("w:color"), BORDER)
            borders.append(b)
        pr.append(borders)
        mar = OxmlElement("w:tblCellMar")
        for side, v in (("top", 40), ("bottom", 40), ("left", 80), ("right", 80)):
            e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); mar.append(e)
        pr.append(mar)
        hdr = t.rows[0]._tr.get_or_add_trPr()
        h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); hdr.append(h)
        for i, row in enumerate(t.rows):
            for cell in row.cells:
                if i == 0:
                    shade(cell._tc.get_or_add_tcPr(), HEADER_FILL)
                for p in cell.paragraphs:
                    p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.line_spacing = 1.05
                    for r in p.runs:
                        r.font.size = Pt(9.5)
                        if i == 0: r.bold = True


def space_after_tables(doc):
    """A paragraph that directly follows a table gets some air above it."""
    prev = None
    for el in doc.element.body:
        if prev is not None and prev.tag == qn("w:tbl") and el.tag == qn("w:p"):
            ppr = el.get_or_add_pPr()
            sp = ppr.find(qn("w:spacing"))
            if sp is None:
                sp = OxmlElement("w:spacing"); ppr.append(sp)
            sp.set(qn("w:before"), "200")
        prev = el


def size_images(doc, max_cm=16.0):
    for s in doc.inline_shapes:
        if s.width > Cm(max_cm):
            ratio = Cm(max_cm) / s.width
            s.width, s.height = Cm(max_cm), int(s.height * ratio)


def field_run(paragraph, instr):
    run = paragraph.add_run()
    for tag, text in (("begin", None), (None, instr), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        run._r.append(el)
    return run


def header_footer(doc):
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.2)
        s.top_margin, s.bottom_margin = Cm(2.0), Cm(2.0)
        hp = s.header.paragraphs[0]
        hp.text = "DriverGuard · User and Technical Manual"
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for r in hp.runs: r.font.size = Pt(8.5); r.font.color.rgb = MUTED; r.font.name = FONT
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run("Page "); r.font.size = Pt(9); r.font.color.rgb = MUTED
        r = field_run(fp, "PAGE"); r.font.size = Pt(9); r.font.color.rgb = MUTED
        title_pg = OxmlElement("w:titlePg"); s._sectPr.append(title_pg)   # no header/footer on the cover


def cover(doc):
    first = doc.element.body[0]
    paras = []

    def add(text, size, bold=False, color=INK, before=0, after=6):
        p = doc.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
        r = p.add_run(text); r.font.size = Pt(size); r.bold = bold; r.font.color.rgb = color; r.font.name = FONT
        paras.append(p)
        return p

    add("DriverGuard", 40, True, ACCENT, before=150, after=4)
    add("User and Technical Manual", 22, False, INK, after=24)
    add("Intelligent Safety Monitoring System for Drivers using IoT and AI", 13, True, INK, after=4)
    add("Graduation thesis prototype", 11, False, MUTED, after=120)
    add("Version 1.0", 10.5, False, MUTED, after=2)
    add(date.today().strftime("%B %Y"), 10.5, False, MUTED, after=2)
    p = add("github.com/azizkuchkarov/Diploma-work", 10.5, False, ACCENT, after=0)
    p.add_run().add_break(WD_BREAK.PAGE)
    for p in paras:
        first.addprevious(p._p)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        ref, md = Path(tmp) / "ref.docx", Path(tmp) / "manual.md"
        build_reference(ref)
        md.write_text(prepare_markdown())
        subprocess.run(["pandoc", str(md), "-f", "gfm", "-o", str(OUT), "--reference-doc", str(ref),
                        "--resource-path", str(HERE), "--toc", "--toc-depth=2", "-M", "toc-title=Contents",
                        "--syntax-highlighting=none"], check=True)
    doc = Document(OUT)
    for p in doc.paragraphs:
        if p.style.name == "Source Code":
            for r in p.runs:
                r.font.name = MONO; r.font.size = Pt(8.5); r.font.color.rgb = INK
    style_tables(doc)
    space_after_tables(doc)
    size_images(doc)
    header_footer(doc)
    cover(doc)
    upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true"); doc.settings.element.append(upd)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()

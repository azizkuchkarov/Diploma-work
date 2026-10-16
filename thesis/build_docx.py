"""Builds the thesis as a Word document: thesis/Diploma_Thesis.docx

All page and font settings are in FORMAT below - change them when the university requirements arrive,
fill in TITLE_PAGE, and run:
    ../code/.venv/bin/python build_docx.py
Requires pandoc (brew install pandoc) and python-docx.
"""
import re
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
OUT = HERE / "Diploma_Thesis.docx"
PARTS = ["00_introduction.md", "01_chapter1.md", "02_chapter2.md", "03_chapter3.md", "04_conclusion.md",
         "references.md"]

FORMAT = {
    "font": "Times New Roman", "size": 14, "line_spacing": 1.5, "first_indent_cm": 1.25,
    "margins_mm": {"left": 30, "right": 15, "top": 20, "bottom": 20},
    "table_size": 12, "caption_size": 12, "code_size": 10,
}

TITLE_PAGE = [  # (text, size, bold, space_after_pt)
    ("MINISTRY OF HIGHER EDUCATION, SCIENCE AND INNOVATION", 14, True, 0),
    ("OF THE REPUBLIC OF UZBEKISTAN", 14, True, 18),
    ("[UNIVERSITY NAME]", 14, True, 6),
    ("Faculty of [FACULTY NAME]", 14, False, 0),
    ("Department of [DEPARTMENT NAME]", 14, False, 60),
    ("GRADUATION THESIS", 16, True, 6),
    ("for the bachelor's degree in [FIELD OF STUDY, code]", 14, False, 36),
    ("Topic:", 14, False, 6),
    ("INTELLIGENT SAFETY MONITORING SYSTEM FOR DRIVERS USING IOT AND AI", 16, True, 80),
]
TITLE_SIGNATURES = [
    "Student: __________  [Full name], gr. [___]",
    "Supervisor: __________  [Degree, full name]",
    "Head of department: __________  [Full name]",
    "Admitted to defence: «___» ____________ 2026",
]
TITLE_CITY = "Tashkent – 2026"


# ------------------------------------------------------------------ Markdown preparation
def prepare_markdown() -> str:
    text = []
    for name in PARTS:
        s = (HERE / name).read_text()
        # The image alt text becomes the Word caption; drop the duplicate italic caption line under it
        s = re.sub(r"(!\[[^\]]*\]\([^)]*\))\n\n\*Figure \d+\.\d+\.[^\n]*\*", r"\1", s)
        # Make "Figure 2.1. ..." captions use the same "Figure N.N. text" form
        text.append(s.strip())
    return "\n\n".join(text) + "\n"


# ------------------------------------------------------------------ reference document (styles)
def set_font(style, size=None, bold=None, italic=None, color=None):
    f = style.font
    f.name = FORMAT["font"]
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts"); rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), FORMAT["font"])
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        fonts.attrib.pop(qn(attr), None)
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    f.color.rgb = color or RGBColor(0, 0, 0)


def para(style, align=None, indent=None, spacing=None, before=0, after=0, keep_next=None, page_break=None):
    pf = style.paragraph_format
    if align is not None: pf.alignment = align
    if indent is not None: pf.first_line_indent = Cm(indent)
    if spacing is not None:
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.line_spacing = spacing
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if keep_next is not None: pf.keep_with_next = keep_next
    if page_break is not None: pf.page_break_before = page_break


def build_reference(path: Path):
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    doc = Document(path)
    st = doc.styles
    size, ls, ind = FORMAT["size"], FORMAT["line_spacing"], FORMAT["first_indent_cm"]
    for name in ("Normal", "Body Text", "First Paragraph"):
        set_font(st[name], size)
        para(st[name], WD_ALIGN_PARAGRAPH.JUSTIFY, ind, ls)
    set_font(st["Compact"], size); para(st["Compact"], WD_ALIGN_PARAGRAPH.LEFT, 0, ls)
    set_font(st["Heading 1"], size, bold=True)
    para(st["Heading 1"], WD_ALIGN_PARAGRAPH.CENTER, 0, ls, before=0, after=12, keep_next=True, page_break=True)
    for h in ("Heading 2", "Heading 3"):
        set_font(st[h], size, bold=True)
        para(st[h], WD_ALIGN_PARAGRAPH.LEFT, ind, ls, before=12, after=6, keep_next=True)
    set_font(st["Title"], 16, bold=True)
    for name in ("Image Caption", "Table Caption"):
        if name in [s.name for s in st]:
            set_font(st[name], FORMAT["caption_size"], italic=False)
            para(st[name], WD_ALIGN_PARAGRAPH.CENTER, 0, 1.0, before=3, after=12)
    for name in ("Figure", "Captioned Figure"):
        if name in [s.name for s in st]:
            para(st[name], WD_ALIGN_PARAGRAPH.CENTER, 0, 1.0, before=6, after=0, keep_next=True)
    if "Source Code" not in [s.name for s in st]:
        st.add_style("Source Code", WD_STYLE_TYPE.PARAGRAPH)   # style id "SourceCode", used by pandoc
    code = st["Source Code"]
    code.font.name = "Courier New"; code.font.size = Pt(FORMAT["code_size"])
    para(code, WD_ALIGN_PARAGRAPH.LEFT, 0, 1.0, before=3, after=6)
    code.paragraph_format.left_indent = Cm(1.0)
    for name in ("Verbatim Char",):
        if name in [s.name for s in st]:
            st[name].font.name = "Courier New"; st[name].font.size = Pt(FORMAT["code_size"])
    for name in ("Block Text",):
        set_font(st[name], FORMAT["caption_size"], italic=True)
        para(st[name], WD_ALIGN_PARAGRAPH.CENTER, 0, 1.0, before=6, after=6)
    if "TOC Heading" in [s.name for s in st]:
        set_font(st["TOC Heading"], size, bold=True); para(st["TOC Heading"], WD_ALIGN_PARAGRAPH.CENTER, 0, ls)
    for name in ("Hyperlink",):
        if name in [s.name for s in st]:
            st[name].font.color.rgb = RGBColor(0, 0, 0)
    doc.save(path)


# ------------------------------------------------------------------ post-processing
def add_page_number(section):
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        run._r.append(el)
    run.font.name = FORMAT["font"]; run.font.size = Pt(12)


def insert_title_page(doc):
    body = doc.element.body
    first = body[0]
    paragraphs = []

    def make(text, size, bold, after, align=WD_ALIGN_PARAGRAPH.CENTER):
        p = doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0); pf.space_after = Pt(after); pf.line_spacing = 1.15
        r = p.add_run(text); r.bold = bold; r.font.size = Pt(size); r.font.name = FORMAT["font"]
        paragraphs.append(p)
        return p

    for text, size, bold, after in TITLE_PAGE:
        make(text, size, bold, after)
    for line in TITLE_SIGNATURES:
        p = make(line, 14, False, 10, WD_ALIGN_PARAGRAPH.LEFT)
        p.paragraph_format.left_indent = Cm(5.0)
    city = make(TITLE_CITY, 14, True, 0)
    city.paragraph_format.space_before = Pt(70)
    city.add_run().add_break(WD_BREAK.PAGE)
    for p in paragraphs:
        first.addprevious(p._p)


def style_tables(doc):
    for t in doc.tables:
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl_pr = t._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b = OxmlElement(f"w:{edge}")
            b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "4"); b.set(qn("w:color"), "000000")
            borders.append(b)
        old = tbl_pr.find(qn("w:tblBorders"))
        if old is not None: tbl_pr.remove(old)
        tbl_pr.append(borders)
        # full text width, columns sized to content
        tbl_w = tbl_pr.find(qn("w:tblW"))
        if tbl_w is None:
            tbl_w = OxmlElement("w:tblW"); tbl_pr.append(tbl_w)
        tbl_w.set(qn("w:type"), "pct"); tbl_w.set(qn("w:w"), "5000")
        layout = tbl_pr.find(qn("w:tblLayout"))
        if layout is not None: tbl_pr.remove(layout)
        # repeat the header row on every page
        tr_pr = t.rows[0]._tr.get_or_add_trPr()
        hdr = OxmlElement("w:tblHeader"); hdr.set(qn("w:val"), "true"); tr_pr.append(hdr)
        for i, row in enumerate(t.rows):
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent = Cm(0)
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for r in p.runs:
                        r.font.size = Pt(FORMAT["table_size"])
                        if i == 0: r.bold = True


def fix_table_titles(doc):
    """'**Table 3.1. ...**' paragraphs: no indent, keep with the table."""
    for p in doc.paragraphs:
        if re.match(r"Table \d+\.\d+\.", p.text) and p.runs and p.runs[0].bold:
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(6)


def fix_code_blocks(doc):
    for p in doc.paragraphs:
        if p.style.name == "Source Code":
            pf = p.paragraph_format
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.first_line_indent = Cm(0); pf.left_indent = Cm(1.0)
            pf.line_spacing = 1.0; pf.space_before = Pt(3); pf.space_after = Pt(6)
            for r in p.runs:
                r.font.name = "Courier New"; r.font.size = Pt(FORMAT["code_size"])


def update_fields_on_open(doc):
    """Word fills in the table of contents when the document is opened."""
    el = OxmlElement("w:updateFields"); el.set(qn("w:val"), "true")
    doc.settings.element.append(el)


def size_images(doc, max_width_cm=16.0):
    for shape in doc.inline_shapes:
        if shape.width > Cm(max_width_cm):
            ratio = Cm(max_width_cm) / shape.width
            shape.width = Cm(max_width_cm)
            shape.height = int(shape.height * ratio)


def post_process(path: Path):
    doc = Document(path)
    m = FORMAT["margins_mm"]
    for s in doc.sections:
        s.page_width, s.page_height = Mm(210), Mm(297)
        s.left_margin, s.right_margin = Mm(m["left"]), Mm(m["right"])
        s.top_margin, s.bottom_margin = Mm(m["top"]), Mm(m["bottom"])
        add_page_number(s)
    style_tables(doc)
    fix_table_titles(doc)
    fix_code_blocks(doc)
    size_images(doc)
    update_fields_on_open(doc)
    insert_title_page(doc)
    # The title page has no page number
    sect = doc.sections[0]._sectPr
    title_pg = OxmlElement("w:titlePg"); sect.append(title_pg)
    doc.save(path)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        ref, md = Path(tmp) / "reference.docx", Path(tmp) / "thesis.md"
        build_reference(ref)
        md.write_text(prepare_markdown())
        subprocess.run(["pandoc", str(md), "-f", "markdown+tex_math_dollars", "-o", str(OUT),
                        "--reference-doc", str(ref), "--resource-path", str(HERE), "--toc", "--toc-depth=2",
                        "-M", "toc-title=CONTENTS", "--syntax-highlighting=none"], check=True)
    post_process(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()

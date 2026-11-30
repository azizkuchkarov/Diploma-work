"""Builds the master's thesis as a Word document: thesis/Diploma_Thesis.docx

The layout follows the ITPU "Regulation on the master's qualification work" (section 4) and the
ITPU thesis template (thesis_template_v1m_18.06.docx):
  - Times New Roman 14, A4, margins 30 x 20 x 20 x 20 mm, justified, first line 1.25 cm,
    spacing 0 pt before / 6 pt after, line spacing 1.15;
  - headings: level 1 bold ALL CAPS, level 2 bold, level 3 bold italic, 12 pt before / after;
  - captions of figures, tables and equations under the object, TNR 12 italic, single spacing,
    continuous numbering (Figure 1, Table 1, Equation 1);
  - title page as in the template, front matter numbered with roman numerals, main part from 1.

Run (needs pandoc and, for the page count, LibreOffice):
    ../code/.venv/bin/python build_docx.py
"""
import copy
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
OUT = HERE / "Diploma_Thesis.docx"
LOGO = HERE / "figures" / "itpu_logo.png"
SOFFICE = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
PARTS = ["000_front.md", "00_introduction.md", "01_chapter1.md", "02_chapter2.md", "03_chapter3.md",
         "04_conclusion.md", "references.md", "05_annexes.md"]

FORMAT = {
    "font": "Times New Roman", "size": 14, "line_spacing": 1.15, "first_indent_cm": 1.25,
    "space_after_pt": 6, "margins_mm": {"left": 30, "right": 20, "top": 20, "bottom": 20},
    "table_size": 12, "caption_size": 12, "code_size": 11,
    "list_left_cm": 1.25, "list_first_cm": 0.75,
}

TITLE_PAGE = {
    "title": "INTELLIGENT SAFETY MONITORING SYSTEM FOR DRIVERS USING IOT AND AI",
    "author": "AZIZ KUCHKAROV",
    "degree": "MASTER OF SCIENCE",
    "program": "SOFTWARE ENGINEERING",
    "specialization": "Specialization: Data Engineering and AI",
    "university": "IT PARK UNIVERSITY",
    "date": "December 2026",
}


# ------------------------------------------------------------------ Markdown preparation
def counts() -> dict:
    body = "".join((HERE / p).read_text() for p in PARTS if p not in ("000_front.md",))
    return {
        "N_FIGURES": len(re.findall(r"^(?:!\[Figure \d+\.|> \*\*\[Figure \d+)", body, re.M)),
        "N_TABLES": len(re.findall(r"^\*\*Table \d+\.", body, re.M)),
        "N_SOURCES": len(re.findall(r"^\d+\. ", (HERE / "references.md").read_text(), re.M)),
        "N_ANNEXES": len(re.findall(r"^## Annex ", body, re.M)),
    }


def prepare_markdown(n_pages) -> str:
    values = counts() | {"N_PAGES": str(n_pages)}
    text = []
    for name in PARTS:
        s = (HERE / name).read_text()
        for key, val in values.items():
            s = s.replace("{{" + key + "}}", str(val))
        text.append(s.strip())
    return "\n\n".join(text) + "\n"


# ------------------------------------------------------------------ reference document (styles)
def set_font(style, size=None, bold=None, italic=None, caps=None, name=None):
    f = style.font
    font = name or FORMAT["font"]
    f.name = font
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts"); rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), font)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        fonts.attrib.pop(qn(attr), None)
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if caps is not None: f.all_caps = caps
    f.color.rgb = RGBColor(0, 0, 0)


def para(style, align=None, indent=None, spacing=None, before=0, after=0, keep_next=None, page_break=None):
    pf = style.paragraph_format
    if align is not None: pf.alignment = align
    if indent is not None: pf.first_line_indent = Cm(indent)
    pf.left_indent = Cm(0); pf.right_indent = Cm(0)
    if spacing is not None:
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE if spacing == 1.0 else WD_LINE_SPACING.MULTIPLE
        if spacing != 1.0: pf.line_spacing = spacing
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if keep_next is not None: pf.keep_with_next = keep_next
    if page_break is not None: pf.page_break_before = page_break


def get_style(doc, name):
    names = [s.name for s in doc.styles]
    return doc.styles[name] if name in names else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)


def build_reference(path: Path):
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    doc = Document(path)
    st = doc.styles
    size, ls, ind, after = FORMAT["size"], FORMAT["line_spacing"], FORMAT["first_indent_cm"], FORMAT["space_after_pt"]
    J, C = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER
    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        set_font(st[name], size)
        para(st[name], J, ind, ls, 0, after)
    set_font(st["Heading 1"], size, bold=True, italic=False, caps=True)
    para(st["Heading 1"], J, 0, ls, 12, 12, keep_next=True, page_break=True)
    set_font(st["Heading 2"], size, bold=True, italic=False)
    para(st["Heading 2"], J, 0, ls, 12, 12, keep_next=True)
    set_font(st["Heading 3"], size, bold=True, italic=True)
    para(st["Heading 3"], J, 0, ls, 12, 12, keep_next=True)
    for name in ("Image Caption", "Table Caption", "Equation Caption"):
        s = get_style(doc, name)
        set_font(s, FORMAT["caption_size"], bold=False, italic=True)
        para(s, J, ind, 1.0, 6, 12)
    for name in ("Figure", "Captioned Figure"):
        s = get_style(doc, name)
        para(s, C, ind, 1.0, 6, 0, keep_next=True)
    label = get_style(doc, "Chapter Label")
    set_font(label, size, bold=True)
    para(label, J, 0, ls, 12, 12, keep_next=True, page_break=True)
    toc_title = get_style(doc, "Contents Title")
    set_font(toc_title, size, bold=True, caps=True)
    para(toc_title, J, 0, ls, 12, 12, keep_next=True, page_break=True)
    for i in (1, 2, 3):
        s = get_style(doc, f"toc {i}")
        set_font(s, size)
        para(s, WD_ALIGN_PARAGRAPH.LEFT, 0, ls, 0, 3)
        s.paragraph_format.left_indent = Cm(0.6 * (i - 1))
    s = get_style(doc, "table of figures")
    set_font(s, size); para(s, WD_ALIGN_PARAGRAPH.LEFT, 0, ls, 0, 3)
    code = get_style(doc, "Source Code")
    set_font(code, FORMAT["code_size"], name="Courier New")
    para(code, WD_ALIGN_PARAGRAPH.LEFT, 0, ls, 0, 6)
    if "Verbatim Char" in [s.name for s in st]:
        st["Verbatim Char"].font.name = "Courier New"; st["Verbatim Char"].font.size = Pt(12)
    set_font(st["Block Text"], FORMAT["caption_size"], italic=True)
    para(st["Block Text"], C, 0, 1.0, 6, 6)
    if "Hyperlink" in [s.name for s in st]:
        st["Hyperlink"].font.color.rgb = RGBColor(0, 0, 0); st["Hyperlink"].font.underline = False
    doc.save(path)


# ------------------------------------------------------------------ helpers
def run_font(run, size=None, bold=None, italic=None):
    run.font.name = FORMAT["font"]
    if size: run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if italic is not None: run.italic = italic


def field_run(paragraph, instr):
    """Appends 'begin + instruction + separate' of a complex field to the paragraph, returns nothing."""
    r = paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin"); r._r.append(b)
    r = paragraph.add_run()
    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = f" {instr} "; r._r.append(t)
    r = paragraph.add_run()
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate"); r._r.append(s)


def field_end(paragraph):
    r = paragraph.add_run()
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); r._r.append(e)


def new_paragraph_before(doc, anchor, text="", style=None):
    p = doc.add_paragraph(text, style=style)
    anchor.addprevious(p._p)
    return p


def add_page_number(section):
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    field_run(p, "PAGE")
    p.add_run("1")
    field_end(p)
    for r in p.runs:
        run_font(r, 12)


# ------------------------------------------------------------------ post-processing
def insert_title_page(doc):
    first = doc.element.body[0]
    tp = TITLE_PAGE

    def make(text="", size=14, bold=False, before=0, after=0):
        p = new_paragraph_before(doc, first)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0); pf.space_before = Pt(before); pf.space_after = Pt(after)
        pf.line_spacing = 1.15
        if text:
            run_font(p.add_run(text), size, bold)
        return p

    logo = make(after=0)
    logo.add_run().add_picture(str(LOGO), width=Cm(6.9))
    make(tp["title"], 16, True, before=110, after=24)
    make("by", after=12)
    make(tp["author"], 14, True, after=0)
    make("A thesis submitted in partial fulfilment of", before=110)
    make("the requirements for the degree of", after=12)
    make(tp["degree"], 14, True, after=6)
    make("in", after=6)
    make(tp["program"], 14, True, after=6)
    make(tp["specialization"])
    make(tp["university"], 14, True, before=120)
    make(tp["date"])


def chapter_labels(doc):
    for p in doc.paragraphs:
        if p.style.name != "Heading 1":
            continue
        m = re.match(r"CHAPTER (\d+)\.\s*(.+)", p.text)
        if not m:
            continue
        label = new_paragraph_before(doc, p._p, f"Chapter {m.group(1)}", style="Chapter Label")
        title = m.group(2)
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        p.runs[0].text = title
        p.paragraph_format.page_break_before = False


def heading_entries(doc):
    entries = []
    for p in doc.paragraphs:
        if p.style.name in ("Heading 1", "Heading 2", "Heading 3") and p.text.strip():
            entries.append((int(p.style.name[-1]), p.text.strip()))
    return entries


def caption_entries(doc, style):
    return [p.text.strip() for p in doc.paragraphs if p.style.name == style]


def insert_field_list(doc, marker_p, instr, entries, title=None):
    """Replaces the marker paragraph with a field whose cached result already lists the entries
    (Word refreshes the field with page numbers when the document is opened)."""
    anchor = marker_p._p
    if title:
        new_paragraph_before(doc, anchor, title, style="Contents Title")
    if not entries:
        entries = [(1, "")]
    paragraphs = []
    for level, text in entries:
        style = "table of figures" if level == 0 else f"toc {level}"
        paragraphs.append(new_paragraph_before(doc, anchor, style=style))
    field_run(paragraphs[0], instr)
    for p, (_, text) in zip(paragraphs, entries):
        p.add_run(text)
    field_end(paragraphs[-1])
    anchor.getparent().remove(anchor)


def lists_and_markers(doc):
    for p in list(doc.paragraphs):
        if p.text.strip() == "TOCMARKER":
            insert_field_list(doc, p, 'TOC \\o "1-3" \\h \\z \\u', heading_entries(doc), title="TABLE OF CONTENTS")
    for p in list(doc.paragraphs):
        if p.text.strip() == "LOFMARKER":
            insert_field_list(doc, p, 'TOC \\h \\z \\c "Figure"',
                              [(0, t) for t in caption_entries(doc, "Image Caption")])
        elif p.text.strip() == "LOTMARKER":
            insert_field_list(doc, p, 'TOC \\h \\z \\c "Table"',
                              [(0, t) for t in caption_entries(doc, "Table Caption")])


def table_captions(doc):
    """'Table N. ...' paragraphs go under their table (regulation 4.4.4), TNR 12 italic."""
    body = doc.element.body
    for p in list(doc.paragraphs):
        if not re.match(r"Table \d+\.", p.text):
            continue
        nxt = p._p.getnext()
        if nxt is None or nxt.tag != qn("w:tbl"):
            continue
        p.style = doc.styles["Table Caption"]
        for r in p.runs:
            r.bold = False; r.italic = None
        nxt.addnext(p._p)
    for p in doc.paragraphs:
        if re.match(r"Equation \d+\.", p.text):
            p.style = doc.styles["Equation Caption"]
            for r in p.runs:
                r.italic = None


NUMERIC = re.compile(r"^[≈≤≥<>~±+\-–−]?\s*[\d][\d\s.,%×·/:–\-]*(\s?(ms|s|MB|KB|GB|USD|bpm|Hz|g|°|bytes/s|mg/L))?\s*$")


def cell_kind(text):
    t = text.strip().strip("*")
    if t in ("—", "-", "–", "✓", "↑", "↓"):
        return "center"
    if t and NUMERIC.match(t):
        return "right"
    return "left"


def style_tables(doc):
    align = {"left": WD_ALIGN_PARAGRAPH.LEFT, "right": WD_ALIGN_PARAGRAPH.RIGHT, "center": WD_ALIGN_PARAGRAPH.CENTER}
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
        tbl_w = tbl_pr.find(qn("w:tblW"))
        if tbl_w is None:
            tbl_w = OxmlElement("w:tblW"); tbl_pr.append(tbl_w)
        tbl_w.set(qn("w:type"), "pct"); tbl_w.set(qn("w:w"), "5000")
        layout = tbl_pr.find(qn("w:tblLayout"))
        if layout is not None: tbl_pr.remove(layout)
        tr_pr = t.rows[0]._tr.get_or_add_trPr()
        hdr = OxmlElement("w:tblHeader"); hdr.set(qn("w:val"), "true"); tr_pr.append(hdr)
        # column alignment: right only if every body cell of the column is numeric
        ncols = len(t.columns)
        col_kind = []
        for c in range(ncols):
            kinds = {cell_kind(row.cells[c].text) for row in t.rows[1:] if c < len(row.cells) and row.cells[c].text.strip()}
            col_kind.append("right" if kinds and kinds <= {"right", "center"} and "right" in kinds else "left")
        for i, row in enumerate(t.rows):
            for c, cell in enumerate(row.cells):
                if i == 0:
                    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                kind = cell_kind(cell.text) if i > 0 else col_kind[min(c, ncols - 1)]
                for p in cell.paragraphs:
                    pf = p.paragraph_format
                    pf.first_line_indent = Cm(0); pf.left_indent = Cm(0)
                    pf.line_spacing = 1.0; pf.space_before = Pt(0); pf.space_after = Pt(0)
                    pf.alignment = align[kind]
                    for r in p.runs:
                        r.font.size = Pt(FORMAT["table_size"])
                        r.font.name = FORMAT["font"]   # also inline code (regulation: table text TNR 12)
                        rpr = r._r.get_or_add_rPr()
                        rs = rpr.find(qn("w:rStyle"))
                        if rs is not None: rpr.remove(rs)
                        if i == 0: r.bold = True


def style_lists(doc):
    """Lists: left 1.25 cm, first line 0.75 cm, 0/6 pt, 1.15; bullet marker '–' (regulation, Table 3)."""
    for p in doc.paragraphs:
        ppr = p._p.pPr
        if ppr is None or ppr.find(qn("w:numPr")) is None:
            continue
        pf = p.paragraph_format
        pf.left_indent = Cm(FORMAT["list_left_cm"]); pf.first_line_indent = Cm(FORMAT["list_first_cm"])
        pf.space_before = Pt(0); pf.space_after = Pt(FORMAT["space_after_pt"])
        pf.line_spacing = FORMAT["line_spacing"]
        # bibliography entries with long DOIs look broken when justified
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT if "https://" in p.text else WD_ALIGN_PARAGRAPH.JUSTIFY
    numbering = doc.part.numbering_part.element
    for lvl in numbering.iter(qn("w:lvl")):
        fmt = lvl.find(qn("w:numFmt"))
        if fmt is not None and fmt.get(qn("w:val")) == "bullet":
            lvl.find(qn("w:lvlText")).set(qn("w:val"), "–")
            rpr = lvl.find(qn("w:rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr"); lvl.append(rpr)
            for f in rpr.findall(qn("w:rFonts")):
                rpr.remove(f)
            fonts = OxmlElement("w:rFonts")
            for a in ("w:ascii", "w:hAnsi", "w:cs"):
                fonts.set(qn(a), FORMAT["font"])
            rpr.append(fonts)
        suff = lvl.find(qn("w:suff"))
        if suff is None:
            suff = OxmlElement("w:suff"); lvl.append(suff)
        suff.set(qn("w:val"), "space")


def size_images(doc, max_width_cm=15.0, slide_width_cm=16.0):
    for shape in doc.inline_shapes:
        if shape.width > Cm(max_width_cm):
            ratio = Cm(max_width_cm) / shape.width
            shape.width = Cm(max_width_cm)
            shape.height = int(shape.height * ratio)
    # Annex C: presentation slides, two per page in portrait orientation (regulation 3.9.2)
    in_slides = False
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading"):
            in_slides = p.text.startswith("Annex C")
            continue
        if not in_slides:
            continue
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(6)
        for d in p._p.findall(".//" + qn("wp:inline")):
            ext = d.find(qn("wp:extent"))
            cx, cy = int(ext.get("cx")), int(ext.get("cy"))
            new_cx = int(Cm(slide_width_cm)); new_cy = int(cy * new_cx / cx)
            ext.set("cx", str(new_cx)); ext.set("cy", str(new_cy))
            for a_ext in d.findall(".//{http://schemas.openxmlformats.org/drawingml/2006/main}ext"):
                if a_ext.get("cx"):
                    a_ext.set("cx", str(new_cx)); a_ext.set("cy", str(new_cy))


def sections_and_page_numbers(doc):
    """Title page + front matter: roman numerals (none shown on the title page); main part from 1."""
    s = doc.sections[0]
    m = FORMAT["margins_mm"]
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.left_margin, s.right_margin = Mm(m["left"]), Mm(m["right"])
    s.top_margin, s.bottom_margin = Mm(m["top"]), Mm(m["bottom"])
    add_page_number(s)
    intro = next(p for p in doc.paragraphs if p.style.name == "Heading 1" and p.text.strip() == "INTRODUCTION")
    intro.paragraph_format.page_break_before = False
    prev = intro._p.getprevious()
    body_sect = doc.element.body.sectPr
    front = copy.deepcopy(body_sect)
    for tag in ("w:pgNumType", "w:titlePg"):
        for el in front.findall(qn(tag)):
            front.remove(el)
    num = OxmlElement("w:pgNumType"); num.set(qn("w:fmt"), "lowerRoman"); num.set(qn("w:start"), "1")
    cols = front.find(qn("w:cols"))
    (cols.addprevious if cols is not None else front.append)(num)
    front.append(OxmlElement("w:titlePg"))
    prev.get_or_add_pPr().append(front) if hasattr(prev, "get_or_add_pPr") else None
    for el in body_sect.findall(qn("w:pgNumType")):
        body_sect.remove(el)
    num = OxmlElement("w:pgNumType"); num.set(qn("w:fmt"), "decimal"); num.set(qn("w:start"), "1")
    cols = body_sect.find(qn("w:cols"))
    (cols.addprevious if cols is not None else body_sect.append)(num)


def update_fields_on_open(doc):
    el = OxmlElement("w:updateFields"); el.set(qn("w:val"), "true")
    doc.settings.element.append(el)


def demote_statement(doc):
    """The statement of independent work is required by the regulation (3.3.6) but is not a
    template section: keep it on its own page with a bold title, outside the table of contents."""
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip() == "STATEMENT OF INDEPENDENT WORK":
            p.style = doc.styles["Contents Title"]


def center_equations(doc):
    """Display equations are centred (regulation 4.4.3)."""
    M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
    for p in doc.paragraphs:
        paras = p._p.findall(f".//{M}oMathPara")
        if not paras:
            continue
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(FORMAT["first_indent_cm"])
        for mp in paras:
            ppr = mp.find(f"{M}oMathParaPr")
            if ppr is None:
                ppr = OxmlElement("m:oMathParaPr"); mp.insert(0, ppr)
            jc = ppr.find(f"{M}jc")
            if jc is None:
                jc = OxmlElement("m:jc"); ppr.append(jc)
            jc.set(f"{M}val", "center")


def seq_captions(doc):
    """Captions use Word SEQ fields ("Figure {SEQ Figure}. ..."), so that Word builds the lists of
    figures and tables from them and keeps the numbering consecutive."""
    kinds = {"Image Caption": "Figure", "Table Caption": "Table", "Equation Caption": "Equation"}
    for p in doc.paragraphs:
        label = kinds.get(p.style.name)
        if not label:
            continue
        m = re.match(rf"{label} (\d+)\.(.*)", p.text, re.S)
        if not m:
            continue
        for r in list(p.runs):
            r._r.getparent().remove(r._r)
        p.add_run(f"{label} ")
        field_run(p, f"SEQ {label} \\* ARABIC")
        p.add_run(m.group(1))
        field_end(p)
        p.add_run("." + m.group(2))


def word_update_fields(path: Path) -> bool:
    """Lets Microsoft Word (if installed) fill in the table of contents and the lists of figures and
    tables with page numbers, so that the delivered file needs no manual 'Update field'."""
    if not Path("/Applications/Microsoft Word.app").exists():
        return False
    doc = Document(path)
    for el in doc.settings.element.findall(qn("w:updateFields")):
        doc.settings.element.remove(el)
    doc.save(path)
    script = f'''
set f to POSIX file "{path}"
tell application "Microsoft Word"
    open f
    delay 2
    set d to active document
    set n to count of (get tables of contents of d)
    repeat with i from 1 to n
        update (table of contents i of d)
    end repeat
    set m to count of (get tables of figures of d)
    repeat with i from 1 to m
        update (table of figures i of d)
    end repeat
    repeat with i from 1 to n
        update (table of contents i of d)
    end repeat
    save d
    close d saving no
end tell'''
    try:
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True, timeout=300)
        return True
    except (subprocess.SubprocessError, OSError) as e:
        print("Word update failed:", e)
        doc = Document(path); update_fields_on_open(doc); doc.save(path)
        return False


def post_process(path: Path):
    doc = Document(path)
    demote_statement(doc)
    center_equations(doc)
    chapter_labels(doc)
    table_captions(doc)
    seq_captions(doc)
    style_tables(doc)
    style_lists(doc)
    size_images(doc)
    lists_and_markers(doc)
    insert_title_page(doc)
    sections_and_page_numbers(doc)
    update_fields_on_open(doc)
    doc.save(path)


def ensure_logo():
    if LOGO.exists():
        return
    template = Path.home() / "Downloads" / "thesis_template_v1m_18.06.docx"
    with zipfile.ZipFile(template) as z:
        LOGO.write_bytes(z.read("word/media/image1.png"))


def build(n_pages):
    ensure_logo()
    with tempfile.TemporaryDirectory() as tmp:
        ref, md = Path(tmp) / "reference.docx", Path(tmp) / "thesis.md"
        build_reference(ref)
        md.write_text(prepare_markdown(n_pages))
        subprocess.run(["pandoc", str(md), "-f", "markdown+tex_math_dollars",
                        "-o", str(OUT), "--reference-doc", str(ref), "--resource-path", str(HERE),
                        "--syntax-highlighting=none"], check=True)
    post_process(OUT)


def page_count():
    if not SOFFICE.exists():
        return None
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([str(SOFFICE), "--headless", "--convert-to", "pdf", "--outdir", tmp, str(OUT)],
                       check=True, capture_output=True)
        pdf = (Path(tmp) / OUT.with_suffix(".pdf").name).read_bytes()
        shutil.copy(Path(tmp) / OUT.with_suffix(".pdf").name, HERE / "Diploma_Thesis_preview.pdf")
        return len(re.findall(rb"/Type\s*/Page[^s]", pdf))


def main():
    build("__")
    n = page_count()
    if n:
        build(n)
    updated = word_update_fields(OUT)
    page_count()
    print("saved", OUT, "| pages:", n, "| fields updated by Word:", updated)


if __name__ == "__main__":
    main()

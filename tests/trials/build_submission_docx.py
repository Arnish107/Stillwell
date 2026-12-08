"""SUBMISSION/submission.md -> SUBMISSION/Stillwell-submission.docx (Times New Roman 12, APA-style hanging indent)."""
import re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Inches, Pt, RGBColor

OUT = Path(__file__).resolve().parents[2] / "SUBMISSION"
doc = Document()
for s in doc.sections:
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
for name in ("Normal", "Heading 1", "Heading 2", "List Bullet"):
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for k in [a for a in rf.attrib if "Theme" in a]:
        del rf.attrib[k]
    if name.startswith("Heading"):
        st.font.color.rgb = RGBColor(0, 0, 0)
doc.styles["Normal"].font.size = Pt(12)


def runs(p, text):
    for part in re.split(r"(\*\*.+?\*\*|\*.+?\*)", text):
        if part.startswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and len(part) > 1:
            p.add_run(part[1:-1]).italic = True
        elif part:
            p.add_run(part)


def table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not set(r) <= set("|-: ")]
    t = doc.add_table(rows=len(cells), cols=len(cells[0]))
    t.style = "Table Grid"
    widths = [1.0, 2.75, 2.75] if len(cells[0]) == 3 else [2.75, 3.75]
    for i, row in enumerate(cells):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            c.text = ""
            runs(c.paragraphs[0], f"**{val}**" if i == 0 else val)
            for r in c.paragraphs[0].runs:
                r.font.size = Pt(10)


section, pending, first = "", [], True
for line in (OUT / "submission.md").read_text(encoding="utf-8").splitlines() + [""]:
    if line.startswith("|"):
        pending.append(line)
        continue
    if pending:
        table(pending)
        pending = []
    if not line.strip():
        continue
    if line.startswith("# "):
        section = line[2:]
        if not first and section != "Design and Methodology":
            doc.add_page_break()
        first = False
        doc.add_heading(section, 1)
    elif line.startswith("## "):
        doc.add_heading(line[3:], 2)
    elif line.startswith("!["):
        path = OUT / re.search(r"\((.+)\)", line).group(1)
        if "figure5" in path.name:   # tall screenshot
            doc.add_picture(str(path), height=Inches(7.5))
        else:
            doc.add_picture(str(path), width=Inches(6.5))
    elif line.startswith("- "):
        runs(doc.add_paragraph(style="List Bullet"), line[2:])
    else:
        p = doc.add_paragraph()
        runs(p, line)
        if section in ("Research Problem", "Design and Methodology"):
            p.paragraph_format.first_line_indent = Inches(0.5)
            p.paragraph_format.line_spacing = 2.0
        elif section == "Works Cited":
            p.paragraph_format.left_indent = Inches(0.5)
            p.paragraph_format.first_line_indent = Inches(-0.5)
            p.paragraph_format.line_spacing = 2.0

doc.save(OUT / "Stillwell-submission.docx")
print("saved")

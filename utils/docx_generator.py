import io
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def build_cv_docx(content):
    doc = Document()

    for section in doc.sections:
        section.left_margin = Cm(2)
        section.right_margin = Cm(2)
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)

    name = content.get("name", "Your Name")
    name_para = doc.add_paragraph()
    name_run = name_para.add_run(name)
    name_run.font.size = Pt(22)
    name_run.font.bold = True
    name_run.font.color.rgb = RGBColor(0x1a, 0x1f, 0x4b)
    name_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.add_paragraph()

    def add_section_heading(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x3f, 0x51, 0xb5)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(2)

    courses = content.get("courses", [])
    if courses:
        add_section_heading("Courses Completed")
        for c in courses:
            p = doc.add_paragraph(style="List Bullet")
            run = p.add_run(c.get("title", "").title())
            run.font.bold = True
            run.font.size = Pt(10)
            rest = p.add_run(f" — {c.get('platform','')} | {c.get('level','')}")
            rest.font.size = Pt(10)

    skills = content.get("skills", [])
    if skills:
        add_section_heading("Skills Obtained")
        p = doc.add_paragraph()
        run = p.add_run(" • ".join([s.title() for s in skills]))
        run.font.size = Pt(10)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

def build_cv_pdf(content):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    name_style = ParagraphStyle("Name", fontSize=22, fontName="Helvetica-Bold",
                                 textColor=colors.HexColor("#1a1f4b"), spaceAfter=4)
    section_style = ParagraphStyle("Section", fontSize=12, fontName="Helvetica-Bold",
                                    textColor=colors.HexColor("#3f51b5"), spaceBefore=14, spaceAfter=4)
    body_style = ParagraphStyle("Body", fontSize=10, fontName="Helvetica",
                                 textColor=colors.HexColor("#333333"), spaceAfter=3, leading=14)
    skill_style = ParagraphStyle("Skill", fontSize=10, fontName="Helvetica",
                                  textColor=colors.HexColor("#444444"), spaceAfter=2)

    story = []

    name = content.get("name", "Your Name")
    story.append(Paragraph(name, name_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#3f51b5")))
    story.append(Spacer(1, 0.3*cm))

    courses = content.get("courses", [])
    if courses:
        story.append(Paragraph("Courses Completed", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 0.2*cm))
        for c in courses:
            line = f"<b>{c.get('title','').title()}</b> — {c.get('platform','')} | {c.get('level','')}"
            if c.get("duration"):
                line += f" | {c.get('duration')}"
            story.append(Paragraph(line, body_style))

    skills = content.get("skills", [])
    if skills:
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph("Skills Obtained", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 0.2*cm))
        skill_text = " • ".join([s.title() for s in skills])
        story.append(Paragraph(skill_text, skill_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
from flask import Flask, request, jsonify, render_template, send_file
import pandas as pd
import sqlite3
import json
import os
import io
import ast

# PDF generation
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER

# DOCX generation
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Import your pipeline
from src.data_cleaning import clean_coursera, clean_udemy
from src.skill_extraction import apply_skill_extraction
from src.merge_datasets import merge_datasets
from src.recommender import recommend_courses

app = Flask(__name__)

# -------------------------------
# DATABASE SETUP
# -------------------------------
DB_PATH = "wishlist.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            platform TEXT,
            level TEXT,
            instructor TEXT,
            duration TEXT,
            description TEXT,
            url TEXT,
            skills TEXT,
            progress TEXT DEFAULT 'not_started',
            saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(title, platform)
        )
    """)
    try:
        conn.execute("ALTER TABLE wishlist ADD COLUMN progress TEXT DEFAULT 'not_started'")
    except:
        pass

    conn.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            color TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()


# -------------------------------
# LOAD DATA ON STARTUP
# -------------------------------
print("🚀 Loading and preparing data...")

coursera = pd.read_csv("data/coursera_course_2024.csv")
udemy = pd.read_csv("data/udemy.csv")

coursera = clean_coursera(coursera)
udemy = clean_udemy(udemy)

coursera, udemy, skills_db = apply_skill_extraction(coursera, udemy)

final_df = merge_datasets(coursera, udemy)
final_df = final_df.fillna("")

print("✅ Data ready!")


# -------------------------------
# ROUTES — PAGES
# -------------------------------

@app.route("/")
def ui():
    return render_template("index.html")

@app.route("/wishlist-page")
def wishlist_page():
    return render_template("wishlist.html")

@app.route("/my-resumes")
def my_resumes_page():
    return render_template("my_resumes.html")

@app.route("/resume-builder")
def resume_builder_page():
    return render_template("resume.html")


# -------------------------------
# ROUTES — SEARCH & WISHLIST
# -------------------------------

@app.route("/search", methods=["GET"])
def search():
    query = request.args.get("query", "")

    if not query:
        return jsonify({"error": "Query parameter is required"}), 400

    results = recommend_courses(final_df, query)
    results_json = results.to_dict(orient="records")

    conn = get_db()
    saved_rows = conn.execute("SELECT title, platform FROM wishlist").fetchall()
    conn.close()
    saved_set = {(r["title"].strip().lower(), r["platform"]) for r in saved_rows}

    for course in results_json:
        desc = course.get("description", "")
        course["description"] = desc[:200] + "..." if len(desc) > 200 else desc
        if not course.get("duration") or str(course["duration"]).strip() == "":
            course["duration"] = "Not specified"
        if not course["level"]:
            course["level"] = "Not specified"

        skills = course.get("skills", [])
        if isinstance(skills, list):
            course["skills"] = skills
        else:
            course["skills"] = []

        key = (course["title"].strip().lower(), course["platform"])
        course["saved"] = key in saved_set

    return jsonify(results_json)


@app.route("/save", methods=["POST"])
def save_course():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "Invalid data"}), 400

    skills = data.get("skills", [])
    skills_str = json.dumps(skills if isinstance(skills, list) else [])

    try:
        conn = get_db()
        conn.execute("""
            INSERT OR IGNORE INTO wishlist
                (title, platform, level, instructor, duration, description, url, skills)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("title", ""),
            data.get("platform", ""),
            data.get("level", ""),
            data.get("instructor", ""),
            data.get("duration", ""),
            data.get("description", ""),
            data.get("url", ""),
            skills_str
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "saved"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/unsave", methods=["DELETE"])
def unsave_course():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "Invalid data"}), 400

    conn = get_db()
    conn.execute(
        "DELETE FROM wishlist WHERE title = ? AND platform = ?",
        (data.get("title", ""), data.get("platform", ""))
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "removed"})


@app.route("/wishlist", methods=["GET"])
def get_wishlist():
    conn = get_db()
    rows = conn.execute("SELECT * FROM wishlist ORDER BY saved_at DESC").fetchall()
    conn.close()

    results = []
    for row in rows:
        r = dict(row)
        try:
            r["skills"] = json.loads(r["skills"]) if r["skills"] else []
        except:
            r["skills"] = []
        r["saved"] = True
        results.append(r)

    return jsonify(results)


@app.route("/progress", methods=["PATCH"])
def update_progress():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "Invalid data"}), 400

    progress = data.get("progress", "not_started")
    if progress not in ["not_started", "started", "in_progress", "completed"]:
        return jsonify({"error": "Invalid progress value"}), 400

    conn = get_db()
    conn.execute(
        "UPDATE wishlist SET progress = ? WHERE title = ? AND platform = ?",
        (progress, data.get("title", ""), data.get("platform", ""))
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "updated", "progress": progress})


@app.route("/wishlist/completed", methods=["GET"])
def get_completed_courses():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM wishlist WHERE progress = 'completed' ORDER BY saved_at DESC"
    ).fetchall()
    conn.close()

    results = []
    for row in rows:
        r = dict(row)
        try:
            r["skills"] = json.loads(r["skills"]) if r["skills"] else []
        except:
            r["skills"] = []
        results.append(r)

    return jsonify(results)


# -------------------------------
# ROUTES — RESUMES
# -------------------------------

RESUME_COLORS = [
    "#4f46e5", "#0891b2", "#059669", "#d97706",
    "#dc2626", "#7c3aed", "#db2777", "#65a30d"
]

@app.route("/resumes", methods=["GET"])
def get_resumes():
    conn = get_db()
    rows = conn.execute("SELECT * FROM resumes ORDER BY updated_at DESC").fetchall()
    conn.close()
    results = []
    for row in rows:
        r = dict(row)
        try:
            r["content"] = json.loads(r["content"])
        except:
            r["content"] = {}
        results.append(r)
    return jsonify(results)


@app.route("/resumes", methods=["POST"])
def create_resume():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "Title is required"}), 400

    title = data.get("title", "").strip()
    content = json.dumps(data.get("content", {}))

    # Auto-assign color based on count
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0]
    color = data.get("color", RESUME_COLORS[count % len(RESUME_COLORS)])

    # Check for duplicate title
    existing = conn.execute("SELECT id, title FROM resumes WHERE title LIKE ?", (f"{title}%",)).fetchall()
    titles = [r["title"] for r in existing]
    if title in titles:
        return jsonify({"error": "duplicate", "existing_titles": titles}), 409

    cursor = conn.execute(
        "INSERT INTO resumes (title, color, content) VALUES (?, ?, ?)",
        (title, color, content)
    )
    conn.commit()
    resume_id = cursor.lastrowid
    conn.close()

    return jsonify({"status": "created", "id": resume_id, "color": color})


@app.route("/resumes/<int:resume_id>", methods=["PATCH"])
def update_resume(resume_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid data"}), 400

    conn = get_db()
    existing = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Resume not found"}), 404

    title = data.get("title", existing["title"]).strip()
    content = json.dumps(data.get("content", json.loads(existing["content"])))

    # Check duplicate title (excluding self)
    dup = conn.execute(
        "SELECT id FROM resumes WHERE title = ? AND id != ?", (title, resume_id)
    ).fetchone()
    if dup:
        conn.close()
        return jsonify({"error": "duplicate"}), 409

    conn.execute(
        "UPDATE resumes SET title = ?, content = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (title, content, resume_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "updated"})


@app.route("/resumes/<int:resume_id>", methods=["DELETE"])
def delete_resume(resume_id):
    conn = get_db()
    conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "deleted"})


# -------------------------------
# PDF & DOCX GENERATION
# -------------------------------

def build_cv_pdf(content):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle("Name", fontSize=22, fontName="Helvetica-Bold",
                                 textColor=colors.HexColor("#1a1f4b"), spaceAfter=4)
    section_style = ParagraphStyle("Section", fontSize=12, fontName="Helvetica-Bold",
                                    textColor=colors.HexColor("#3f51b5"), spaceBefore=14, spaceAfter=4)
    body_style = ParagraphStyle("Body", fontSize=10, fontName="Helvetica",
                                 textColor=colors.HexColor("#333333"), spaceAfter=3, leading=14)
    skill_style = ParagraphStyle("Skill", fontSize=10, fontName="Helvetica",
                                  textColor=colors.HexColor("#444444"), spaceAfter=2)

    story = []

    # Name
    name = content.get("name", "Your Name")
    story.append(Paragraph(name, name_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#3f51b5")))
    story.append(Spacer(1, 0.3*cm))

    # Courses Completed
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

    # Skills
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


def build_cv_docx(content):
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.left_margin = Cm(2)
        section.right_margin = Cm(2)
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)

    # Name
    name = content.get("name", "Your Name")
    name_para = doc.add_paragraph()
    name_run = name_para.add_run(name)
    name_run.font.size = Pt(22)
    name_run.font.bold = True
    name_run.font.color.rgb = RGBColor(0x1a, 0x1f, 0x4b)
    name_para.alignment = WD_ALIGN_PARAGRAPH.LEFT

    doc.add_paragraph()  # spacer

    def add_section_heading(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x3f, 0x51, 0xb5)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(2)

    # Courses Completed
    courses = content.get("courses", [])
    if courses:
        add_section_heading("Courses Completed")
        for c in courses:
            parts = [c.get("title", "").title(), c.get("platform", ""), c.get("level", "")]
            if c.get("duration"):
                parts.append(c.get("duration"))
            p = doc.add_paragraph(style="List Bullet")
            run = p.add_run(c.get("title", "").title())
            run.font.bold = True
            run.font.size = Pt(10)
            rest = p.add_run(f" — {c.get('platform','')} | {c.get('level','')}")
            rest.font.size = Pt(10)

    # Skills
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


@app.route("/resumes/<int:resume_id>/download/pdf", methods=["GET"])
def download_pdf(resume_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Not found"}), 404

    content = json.loads(row["content"])
    title = row["title"]
    buffer = build_cv_pdf(content)

    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{title}.pdf"
    )


@app.route("/resumes/<int:resume_id>/download/docx", methods=["GET"])
def download_docx(resume_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Not found"}), 404

    content = json.loads(row["content"])
    title = row["title"]
    buffer = build_cv_docx(content)

    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name=f"{title}.docx"
    )


# -------------------------------
# RUN SERVER
# -------------------------------
if __name__ == "__main__":
    app.run(debug=True)

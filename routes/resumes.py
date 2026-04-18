from flask import Blueprint, request, jsonify, send_file
import json
from database import get_db
from utils.pdf_generator import build_cv_pdf
from utils.docx_generator import build_cv_docx

resumes_bp = Blueprint("resumes", __name__)

RESUME_COLORS = [
    "#4f46e5", "#0891b2", "#059669", "#d97706",
    "#dc2626", "#7c3aed", "#db2777", "#65a30d"
]

@resumes_bp.route("/resumes", methods=["GET"])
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


@resumes_bp.route("/resumes", methods=["POST"])
def create_resume():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "Title is required"}), 400

    title = data.get("title", "").strip()
    content = json.dumps(data.get("content", {}))

    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0]
    color = data.get("color", RESUME_COLORS[count % len(RESUME_COLORS)])

    existing = conn.execute(
        "SELECT id, title FROM resumes WHERE title LIKE ?", (f"{title}%",)
    ).fetchall()
    titles = [r["title"] for r in existing]
    if title in titles:
        conn.close()
        return jsonify({"error": "duplicate", "existing_titles": titles}), 409

    cursor = conn.execute(
        "INSERT INTO resumes (title, color, content) VALUES (?, ?, ?)",
        (title, color, content)
    )
    conn.commit()
    resume_id = cursor.lastrowid
    conn.close()
    return jsonify({"status": "created", "id": resume_id, "color": color})


@resumes_bp.route("/resumes/<int:resume_id>", methods=["PATCH"])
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


@resumes_bp.route("/resumes/<int:resume_id>", methods=["DELETE"])
def delete_resume(resume_id):
    conn = get_db()
    conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "deleted"})


@resumes_bp.route("/resumes/<int:resume_id>/download/pdf", methods=["GET"])
def download_pdf(resume_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Not found"}), 404

    content = json.loads(row["content"])
    buffer = build_cv_pdf(content)
    return send_file(buffer, mimetype="application/pdf",
                     as_attachment=True, download_name=f"{row['title']}.pdf")


@resumes_bp.route("/resumes/<int:resume_id>/download/docx", methods=["GET"])
def download_docx(resume_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Not found"}), 404

    content = json.loads(row["content"])
    buffer = build_cv_docx(content)
    return send_file(buffer,
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     as_attachment=True, download_name=f"{row['title']}.docx")
from flask import Blueprint, request, jsonify
import json
from database import get_db

wishlist_bp = Blueprint("wishlist", __name__)

@wishlist_bp.route("/save", methods=["POST"])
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


@wishlist_bp.route("/unsave", methods=["DELETE"])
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


@wishlist_bp.route("/wishlist", methods=["GET"])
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


@wishlist_bp.route("/progress", methods=["PATCH"])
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


@wishlist_bp.route("/wishlist/completed", methods=["GET"])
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
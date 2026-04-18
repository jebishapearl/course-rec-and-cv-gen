from flask import Flask, request, jsonify, render_template
import pandas as pd
import sqlite3
import json
import os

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
    # Migration: add progress column if it doesn't exist (for existing DBs)
    try:
        conn.execute("ALTER TABLE wishlist ADD COLUMN progress TEXT DEFAULT 'not_started'")
    except:
        pass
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
# ROUTES
# -------------------------------

@app.route("/")
def ui():
    return render_template("index.html")

@app.route("/wishlist-page")
def wishlist_page():
    return render_template("wishlist.html")


@app.route("/search", methods=["GET"])
def search():
    query = request.args.get("query", "")

    if not query:
        return jsonify({"error": "Query parameter is required"}), 400

    results = recommend_courses(final_df, query)
    results_json = results.to_dict(orient="records")

    # Get saved titles to mark already-saved courses
    conn = get_db()
    saved_rows = conn.execute("SELECT title, platform FROM wishlist").fetchall()
    conn.close()
    saved_set = {(r["title"].strip().lower(), r["platform"]) for r in saved_rows}

    for course in results_json:
        desc = course.get("description", "")
        course["description"] = desc[:200] + "..." if len(desc) > 200 else desc
        if not course["duration"]:
            course["duration"] = "Not specified"
        if not course["level"]:
            course["level"] = "Not specified"

        skills = course.get("skills", [])
        if isinstance(skills, list):
            course["skills"] = skills
        elif isinstance(skills, str) and skills.strip():
            try:
                parsed = ast.literal_eval(skills)
                course["skills"] = parsed if isinstance(parsed, list) else []
            except:
                course["skills"] = [s.strip() for s in skills.split(",") if s.strip()]
        else:
            course["skills"] = []

        # Mark if already saved
        key = (course["title"].strip().lower(), course["platform"])
        course["saved"] = key in saved_set

    return jsonify(results_json)

@app.route("/save", methods=["POST"])
def save_course():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "Invalid data"}), 400

    skills = data.get("skills", [])
    if isinstance(skills, list):
        skills_str = json.dumps(skills)
    else:
        skills_str = json.dumps([])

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
    """CV generator endpoint — returns only completed courses with their skills."""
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
# RUN SERVER
# -------------------------------
if __name__ == "__main__":
    app.run(debug=True)

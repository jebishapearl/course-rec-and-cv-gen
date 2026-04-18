from flask import Blueprint, request, jsonify
from database import get_db
from ml_pipeline import load_data

search_bp = Blueprint("search", __name__)

# final_df is loaded once at import time
final_df, skills_db = load_data()

@search_bp.route("/search", methods=["GET"])
def search():
    from src.recommender import recommend_courses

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
        if not course.get("level"):
            course["level"] = "Not specified"

        skills = course.get("skills", [])
        course["skills"] = skills if isinstance(skills, list) else []

        key = (course["title"].strip().lower(), course["platform"])
        course["saved"] = key in saved_set

    return jsonify(results_json)
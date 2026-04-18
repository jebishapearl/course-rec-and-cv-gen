from flask import Flask, request, jsonify, render_template
import pandas as pd



# Import your pipeline
from src.data_cleaning import clean_coursera, clean_udemy
from src.skill_extraction import apply_skill_extraction
from src.merge_datasets import merge_datasets
from src.recommender import recommend_courses

app = Flask(__name__)

# -------------------------------
# LOAD DATA ON STARTUP (IMPORTANT)
# -------------------------------
print("🚀 Loading and preparing data...")

coursera = pd.read_csv("data/coursera_course_2024.csv")
udemy = pd.read_csv("data/udemy.csv")

coursera = clean_coursera(coursera)
udemy = clean_udemy(udemy)

coursera, udemy, skills_db = apply_skill_extraction(coursera, udemy)

final_df = merge_datasets(coursera, udemy)

# Fill nulls for safety
final_df = final_df.fillna("")

print("✅ Data ready!")

# -------------------------------
# ROUTES
# -------------------------------

#@app.route("/")
#def home():
   # return "Course Recommendation API is running 🚀"

@app.route("/")
def ui():
    return render_template("index.html")


@app.route("/search", methods=["GET"])
def search():
    query = request.args.get("query", "")

    if not query:
        return jsonify({"error": "Query parameter is required"}), 400

    results = recommend_courses(final_df, query)

    # Convert DataFrame → JSON
    results_json = results.to_dict(orient="records")

    # 🔥 Clean + format data for frontend
    for course in results_json:
        # Trim descriptions
        desc = course.get("description", "")
        course["description"] = desc[:200] + "..." if len(desc) > 200 else desc

        # Fix empty fields
        if not course["duration"]:
            course["duration"] = "Not specified"
        if not course["level"]:
            course["level"] = "Not specified"

    return jsonify(results_json)


# -------------------------------
# RUN SERVER
# -------------------------------
if __name__ == "__main__":
    app.run(debug=True)

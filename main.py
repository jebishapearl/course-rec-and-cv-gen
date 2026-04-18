import pandas as pd

# Import your modules
from src.data_cleaning import clean_coursera, clean_udemy
from src.skill_extraction import apply_skill_extraction
from src.merge_datasets import merge_datasets
from src.recommender import recommend_courses

# -------------------------------
# 1. LOAD DATA
# -------------------------------
coursera = pd.read_csv("data/coursera_course_2024.csv")
udemy = pd.read_csv("data/udemy.csv")

print("✅ Data Loaded")

# -------------------------------
# 2. CLEAN DATA
# -------------------------------
coursera = clean_coursera(coursera)
udemy = clean_udemy(udemy)

print("✅ Data Cleaned")

# -------------------------------
# 3. SKILL EXTRACTION
# -------------------------------
coursera, udemy, skills_db = apply_skill_extraction(coursera, udemy)

print("✅ Skills Extracted")
print("Sample skills:", skills_db[:10])

# -------------------------------
# 4. MERGE DATASETS
# -------------------------------
final_df = merge_datasets(coursera, udemy)

print("✅ Datasets Merged")

# -------------------------------
# 5. DEBUG / INSPECTION
# -------------------------------
print("\n🔍 FINAL DATASET PREVIEW:")
print(final_df.head())

print("\n📊 DATASET INFO:")
print(final_df.info())

print("\n❗ MISSING VALUES:")
print(final_df.isnull().sum())

# Check random samples
print("\n🧪 RANDOM SAMPLE CHECK:")
print(final_df.sample(5)[["title", "skills"]])

# -------------------------------
# 6. TEST RECOMMENDER
# -------------------------------
query = input("\n🔎 Enter search query: ")

results = recommend_courses(final_df, query)

print("\n🎯 TOP RECOMMENDATIONS:")
print(results)
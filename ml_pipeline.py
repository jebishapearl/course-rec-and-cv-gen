import pandas as pd
from src.data_cleaning import clean_coursera, clean_udemy
from src.skill_extraction import apply_skill_extraction
from src.merge_datasets import merge_datasets

def load_data():
    print("🚀 Loading and preparing data...")

    coursera = pd.read_csv("data/coursera_course_2024.csv")
    udemy = pd.read_csv("data/udemy.csv")

    coursera = clean_coursera(coursera)
    udemy = clean_udemy(udemy)

    coursera, udemy, skills_db = apply_skill_extraction(coursera, udemy)

    final_df = merge_datasets(coursera, udemy)
    final_df = final_df.fillna("")

    print("✅ Data ready!")
    return final_df, skills_db
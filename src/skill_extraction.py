import ast
import pandas as pd

def clean_skills(skills):
    """
    Handles:
    - "['python', 'sql']" (string list)
    - "Python, SQL"
    - NaN
    """
    if pd.isna(skills):
        return []
    
    skills = str(skills).strip()
    
    # Case 1: string that looks like a list
    if skills.startswith("[") and skills.endswith("]"):
        try:
            parsed = ast.literal_eval(skills)
            return [str(s).strip().lower() for s in parsed]
        except:
            return []
    
    # Case 2: normal comma-separated string
    return [s.strip().lower() for s in skills.split(",") if s.strip()]


def build_skills_db(coursera_df):
    """
    Build global skill database from Coursera dataset
    """
    skills_db = set()
    
    for skill_list in coursera_df["skills"]:
        for skill in skill_list:
            skills_db.add(skill)
    
    return list(skills_db)


def extract_skills(title, subject, skills_db):
    title = str(title).lower()
    
    extracted = [skill for skill in skills_db if skill in title]
    
    if extracted:
        return list(set(extracted))  # remove duplicates
    
    if pd.notna(subject) and subject != "":
        return [str(subject).lower()]
    
    return []


def apply_skill_extraction(coursera_df, udemy_df):
    """
    Apply full skill pipeline
    """
    # Clean Coursera skills
    coursera_df["skills"] = coursera_df["skills"].apply(clean_skills)
    
    # Build skills database
    skills_db = build_skills_db(coursera_df)
    
    # Extract skills for Udemy
    udemy_df["skills"] = udemy_df.apply(
        lambda row: extract_skills(row["title"], row.get("subject", ""), skills_db),
        axis=1
    )
    
    return coursera_df, udemy_df, skills_db
import pandas as pd
import re


def extract_hours(val):
    if pd.isna(val) or val == "":
        return "Not specified"
    match = re.search(r'(\d+)\s*hour', str(val), re.IGNORECASE)
    return f"{match.group(1)} hours" if match else "Not specified"


def clean_coursera(df):
    # Standardize column names
    df.columns = df.columns.str.strip().str.lower()

    # Rename columns
    df = df.rename(columns={
        "enrolled": "num_subscribers",
        "rating": "rating",
        "num_reviews": "num_reviews",
        "skills": "skills",
        "description": "description",
        "level": "level",
        "title": "title",
        "url": "url"
    })

    # Drop unnecessary columns
    df = df.drop(columns=[
        "unnamed: 0",
        "instructor",
        "organization",
        "modules/courses",
        "satisfaction rate"
    ], errors="ignore")

    # Convert numeric columns
    for col in ["rating", "num_reviews", "num_subscribers"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(0)

    # Fill text values
    for col in ["title", "level", "description"]:
        if col in df.columns:
            df[col] = df[col].fillna("").str.lower()

    # Platform
    df["platform"] = "Coursera"

    # Instructor
    if "instructor" in df.columns:
        df["instructor"] = df["instructor"].fillna("").str.lower()
    else:
        df["instructor"] = ""

    # Duration — extract hours from "Schedule" column
    if "schedule" in df.columns:
        df["duration"] = df["schedule"].apply(extract_hours)
    else:
        df["duration"] = "Not specified"

    # Description
    if "description" in df.columns:
        df["description"] = df["description"].fillna("").str.lower()
    else:
        df["description"] = ""

    # URL
    if "url" in df.columns:
        df["url"] = df["url"].fillna("")
    else:
        df["url"] = ""

    return df


def clean_udemy(df):
    # Standardize column names
    df.columns = df.columns.str.strip().str.lower()

    # Rename columns
    df = df.rename(columns={
        "course_title": "title",
        "num_subscribers": "num_subscribers",
        "num_reviews": "num_reviews",
        "content_duration": "duration",
        "subject": "subject",
        "level": "level",
        "url": "url"
    })

    # Fill numeric values
    for col in ["num_reviews", "num_subscribers"]:
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # Fill text values
    for col in ["title", "level", "subject"]:
        if col in df.columns:
            df[col] = df[col].fillna("").str.lower()

    # Add missing columns for consistency
    if "rating" not in df.columns:
        df["rating"] = 0

    if "skills" not in df.columns:
        df["skills"] = None

    # Platform
    df["platform"] = "Udemy"

    # Instructor (not available)
    df["instructor"] = ""

    # Duration
    if "duration" in df.columns:
        df["duration"] = df["duration"].fillna("")
    else:
        df["duration"] = ""

    # Description (not available)
    df["description"] = ""

    # URL
    if "course_url" in df.columns:
        df["url"] = df["course_url"].fillna("")
    elif "url" in df.columns:
        df["url"] = df["url"].fillna("")
    else:
        df["url"] = ""

    return df

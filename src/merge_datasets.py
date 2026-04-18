import pandas as pd

def merge_datasets(coursera_df, udemy_df):
    """
    Merge Coursera and Udemy datasets into one unified dataset
    """
    
    # Ensure both have same columns
    common_columns = [
        "title",
        "rating",
        "num_reviews",
        "num_subscribers",
        "level",
        "skills",
        "platform",
        "instructor",
        "duration",
        "description",
        "url"
    ]
    
    # Add missing columns if needed
    for col in common_columns:
        if col not in coursera_df.columns:
            coursera_df[col] = None
        if col not in udemy_df.columns:
            udemy_df[col] = None
    
    # Select only common columns
    coursera_df = coursera_df[common_columns]
    udemy_df = udemy_df[common_columns]
    
    # Merge
    final_df = pd.concat([coursera_df, udemy_df], ignore_index=True)
    final_df = final_df.fillna("")

    final_df["id"] = final_df.index
    
    # Remove duplicates
    final_df["title"] = final_df["title"].str.strip().str.lower()
    final_df = final_df.drop_duplicates(subset=["title"])
    
    return final_df
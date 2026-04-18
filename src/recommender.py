import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# -------------------------------
# 1. PREPARE TEXT DATA
# -------------------------------
def create_combined_text(df):
    """
    Combine title + skills into one text field
    """
    df = df.copy()

    df["skills_text"] = df["skills"].apply(lambda x: " ".join(x) if isinstance(x, list) else "")
    df["combined_text"] = df["title"] + " " + df["skills_text"]

    return df


# -------------------------------
# 2. NORMALIZE NUMERIC DATA
# -------------------------------
def normalize_column(series):
    if series.max() == series.min():
        return series
    return (series - series.min()) / (series.max() - series.min())


def add_popularity_score(df):
    df = df.copy()

    df["rating_norm"] = normalize_column(df["rating"])
    df["reviews_norm"] = normalize_column(df["num_reviews"])
    df["subs_norm"] = normalize_column(df["num_subscribers"])

    df["popularity_score"] = (
        df["rating_norm"] * 0.4 +
        df["reviews_norm"] * 0.3 +
        df["subs_norm"] * 0.3
    )

    return df


# -------------------------------
# 3. KEYWORD FILTER
# -------------------------------
def keyword_filter(df, query):
    query = query.lower()

    def match(row):
        title_match = query in row["title"]
        skills_match = any(query in skill for skill in row["skills"])
        return title_match or skills_match

    filtered = df[df.apply(match, axis=1)]

    # fallback: if nothing matched → use full dataset
    if len(filtered) == 0:
        return df

    return filtered


# -------------------------------
# 4. HYBRID RECOMMENDER
# -------------------------------
def recommend_courses(df, query, top_n=12):
    df = create_combined_text(df)
    df = add_popularity_score(df)

    # Step 1: Filter
    filtered_df = keyword_filter(df, query)

    # Step 2: TF-IDF
    vectorizer = TfidfVectorizer(stop_words="english")

    tfidf_matrix = vectorizer.fit_transform(filtered_df["combined_text"])

    # Step 3: Query vector
    query_vec = vectorizer.transform([query])

    # Step 4: Cosine similarity
    similarity_scores = cosine_similarity(query_vec, tfidf_matrix).flatten()

    filtered_df = filtered_df.copy()
    filtered_df["similarity"] = similarity_scores

    # Step 5: Final score (HYBRID)
    filtered_df["final_score"] = (
        filtered_df["similarity"] * 0.6 +
        filtered_df["popularity_score"] * 0.4
    )

    # Step 6: Sort
    results = filtered_df.sort_values(by="final_score", ascending=False)

        # Ensure some Udemy courses are included
    udemy_results = results[results["platform"] == "Udemy"].head(3)
    coursera_results = results[results["platform"] == "Coursera"].head(top_n - 3)

    final_results = pd.concat([coursera_results, udemy_results])

    return final_results.head(top_n)[[
        "title",
        "platform",
        "level",
        "instructor",
        "duration",
        "description",
        "url",
        "skills" 
    ]]

    # Step 7: Return top N with required fields
    results = results.head(top_n)

    return results[[
        "title",
        "platform",
        "level",
        "instructor",
        "duration",
        "description",
        "url"
    ]]
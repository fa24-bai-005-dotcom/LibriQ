"""Small content-based recommender. TF-IDF is used when scikit-learn is installed."""
def recommend(interests, books):
    interest_terms = [term.strip().lower() for term in interests.split(",") if term.strip()]
    if not books:
        return []
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        corpus = [
            f"{b.get('title', '')} {b.get('author', '')} {b.get('genre', '')} {b.get('description', '')}"
            for b in books
        ]
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform(corpus + [" ".join(interest_terms)])
        scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    except Exception:
        scores = []
        for book in books:
            text = " ".join(str(book.get(k, "")) for k in ("title", "author", "genre", "description")).lower()
            scores.append(sum(1 for term in interest_terms if term in text) / max(1, len(interest_terms)))
    ranked = []
    for book, score in sorted(zip(books, scores), key=lambda pair: pair[1], reverse=True):
        if book.get("available_copies", 0) > 0:
            ranked.append({
                **book,
                "score": round(float(score) * 100, 1),
                "reason": "Matched your interests: " + (", ".join(interest_terms[:3]) or "general discovery")
            })
    return ranked[:6]

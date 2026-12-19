"""Small, inspectable neuro-symbolic recommender for the LibriQ teaching project.

A two-hidden-layer NumPy MLP predicts a book genre from its metadata. Predictions
are asserted as symbolic facts, then a Horn-clause engine performs inference.
The starter catalog is small, so results are a classroom prototype, not a
validated production recommendation model.
"""
from __future__ import annotations
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

# Variables are strings beginning with '?'. Constants are strings/integers.
# (head, body) Horn clauses. All 25 are executable by the same unification engine.
RULES = [
    (("available", "?B"), [("book", "?B"), ("copies", "?B", "?N"), ("positive", "?N")]),
    (("unavailable", "?B"), [("book", "?B"), ("copies", "?B", 0)]),
    (("technology_book", "?B"), [("predicted_genre", "?B", "programming", "?C")]),
    (("technology_book", "?B"), [("predicted_genre", "?B", "artificial intelligence", "?C")]),
    (("technology_book", "?B"), [("predicted_genre", "?B", "computer science", "?C")]),
    (("science_book", "?B"), [("predicted_genre", "?B", "science", "?C")]),
    (("fiction_book", "?B"), [("predicted_genre", "?B", "fiction", "?C")]),
    (("data_book", "?B"), [("predicted_genre", "?B", "data science", "?C")]),
    (("personal_growth_book", "?B"), [("predicted_genre", "?B", "personal development", "?C")]),
    (("high_confidence_prediction", "?B"), [("predicted_genre", "?B", "?G", "?C"), ("confidence_at_least", "?C", 0.55)]),
    (("low_confidence_prediction", "?B"), [("predicted_genre", "?B", "?G", "?C"), ("confidence_below", "?C", 0.55)]),
    (("neural_evidence", "?B", "?G"), [("predicted_genre", "?B", "?G", "?C")]),
    (("topic_match", "?S", "?B", "?G"), [("student_interested", "?S", "?G"), ("predicted_genre", "?B", "?G", "?C")]),
    (("available_topic_match", "?S", "?B", "?G"), [("topic_match", "?S", "?B", "?G"), ("available", "?B")]),
    (("recommend", "?S", "?B"), [("available_topic_match", "?S", "?B", "?G")]),
    (("recommend_with_strong_evidence", "?S", "?B"), [("recommend", "?S", "?B"), ("high_confidence_prediction", "?B")]),
    (("recommend_with_weak_evidence", "?S", "?B"), [("recommend", "?S", "?B"), ("low_confidence_prediction", "?B")]),
    (("not_recommend", "?S", "?B"), [("student_interested", "?S", "?G"), ("predicted_genre", "?B", "?G", "?C"), ("unavailable", "?B")]),
    (("catalogued_and_predicted", "?B"), [("book", "?B"), ("predicted_genre", "?B", "?G", "?C")]),
    (("borrowable_candidate", "?B"), [("available", "?B"), ("high_confidence_prediction", "?B")]),
    (("genre_evidence", "?B", "?G"), [("predicted_genre", "?B", "?G", "?C"), ("confidence_at_least", "?C", 0.35)]),
    (("eligible_for_reader", "?S", "?B"), [("student_interested", "?S", "?G"), ("genre_evidence", "?B", "?G")]),
    (("eligible_available_for_reader", "?S", "?B"), [("eligible_for_reader", "?S", "?B"), ("available", "?B")]),
    (("recommended_title", "?B"), [("recommend", "reader", "?B")]),
    (("review_prediction", "?B"), [("low_confidence_prediction", "?B")]),
]


def _is_var(x):
    return isinstance(x, str) and x.startswith("?")


def unify(pattern, fact, subst=None):
    subst = dict(subst or {})
    if len(pattern) != len(fact):
        return None
    for p, f in zip(pattern, fact):
        if _is_var(p):
            if p == f:
                continue
            if p in subst and subst[p] != f:
                return None
            subst[p] = f
        elif p != f:
            return None
    return subst


def substitute(atom, subst):
    return tuple(subst.get(x, x) if _is_var(x) else x for x in atom)


def _join(body, facts):
    states = [({}, [])]
    for atom in body:
        next_states = []
        for subst, used in states:
            wanted = substitute(atom, subst)
            for fact in facts:
                match = unify(wanted, fact, subst)
                if match is not None:
                    next_states.append((match, used + [fact]))
        states = next_states
        if not states:
            break
    return states


def forward_chain(facts, rules=None):
    active_rules = RULES if rules is None else rules
    known = set(facts)
    traces = []
    changed = True
    while changed:
        changed = False
        snapshot = list(known)
        for head, body in active_rules:
            for subst, used in _join(body, snapshot):
                derived = substitute(head, subst)
                if derived not in known:
                    known.add(derived)
                    changed = True
                    traces.append({"rule": " + ".join(map(str, body)) + " -> " + str(derived), "used": [list(x) for x in used], "derived": list(derived)})
    return known, traces


def backward_prove(goal, facts, depth=0, seen=None, rules=None):
    active_rules = RULES if rules is None else rules
    """Backward-chain with SLD-style variable substitutions across body goals."""
    def solve_goals(goals, subst, level, visited):
        if not goals:
            return True, [], subst
        if level > 18:
            return False, [], subst
        current = substitute(goals[0], subst)
        remaining = goals[1:]
        # Try matching the current goal directly against ground knowledge facts.
        for fact in facts:
            matched = unify(current, fact, subst)
            if matched is not None:
                ok, trace, final_subst = solve_goals(remaining, matched, level + 1, visited)
                if ok:
                    return True, [{"fact": list(fact), "substitution": {k: v for k, v in matched.items()}, "source": "knowledge base"}] + trace, final_subst
        # Otherwise resolve the goal against each Horn-clause head.
        goal_key = tuple(substitute(current, subst))
        if goal_key in visited:
            return False, [], subst
        next_visited = visited | {goal_key}
        for head, body in active_rules:
            matched = unify(head, current, subst)
            if matched is None:
                continue
            expanded = [substitute(atom, matched) for atom in body] + [substitute(atom, matched) for atom in remaining]
            ok, trace, final_subst = solve_goals(expanded, matched, level + 1, next_visited)
            if ok:
                return True, trace + [{"rule": str(head) + " :- " + str(body), "derived": list(substitute(current, final_subst))}], final_subst
        return False, [], subst

    ok, trace, _ = solve_goals([goal], {}, depth, set(seen or ()))
    return ok, trace


class TinyMLP:
    """Two-hidden-layer softmax MLP trained with mini-batch gradient descent."""
    def __init__(self, input_size, output_size, seed=17):
        rng = np.random.default_rng(seed)
        self.w1 = rng.normal(0, .12, (input_size, 48)); self.b1 = np.zeros(48)
        self.w2 = rng.normal(0, .12, (48, 24)); self.b2 = np.zeros(24)
        self.w3 = rng.normal(0, .12, (24, output_size)); self.b3 = np.zeros(output_size)

    @staticmethod
    def relu(x): return np.maximum(0, x)

    def fit(self, X, y, epochs=450, lr=.035):
        n = len(X); classes = int(y.max()) + 1
        Y = np.eye(classes)[y]
        for _ in range(epochs):
            z1 = X @ self.w1 + self.b1; a1 = self.relu(z1)
            z2 = a1 @ self.w2 + self.b2; a2 = self.relu(z2)
            logits = a2 @ self.w3 + self.b3
            logits -= logits.max(axis=1, keepdims=True)
            probs = np.exp(logits); probs /= probs.sum(axis=1, keepdims=True)
            d3 = (probs - Y) / n
            gw3 = a2.T @ d3; gb3 = d3.sum(axis=0)
            d2 = (d3 @ self.w3.T) * (z2 > 0)
            gw2 = a1.T @ d2; gb2 = d2.sum(axis=0)
            d1 = (d2 @ self.w2.T) * (z1 > 0)
            gw1 = X.T @ d1; gb1 = d1.sum(axis=0)
            for w, g in ((self.w3,gw3),(self.w2,gw2),(self.w1,gw1)): w -= lr*g
            self.b3 -= lr*gb3; self.b2 -= lr*gb2; self.b1 -= lr*gb1
        return self

    def predict_proba(self, X):
        a1 = self.relu(X @ self.w1 + self.b1)
        a2 = self.relu(a1 @ self.w2 + self.b2)
        z = a2 @ self.w3 + self.b3; z -= z.max(axis=1, keepdims=True)
        e = np.exp(z); return e / e.sum(axis=1, keepdims=True)


def predict_books(books):
    """Train on live catalog metadata and return predicted genre + confidence per book."""
    records = list(books)
    if len(records) < 4:
        return {}, {"model": "two-hidden-layer NumPy MLP", "warning": "Add more catalog examples for a useful training set."}
    texts = [f"{b.title} {b.author} {b.description or ''}" for b in records]
    labels = [b.genre.strip().lower() for b in records]
    classes = sorted(set(labels)); class_id = {name:i for i,name in enumerate(classes)}
    vectorizer = TfidfVectorizer(ngram_range=(1,2), max_features=350, sublinear_tf=True)
    X = vectorizer.fit_transform(texts).toarray().astype(np.float64)
    y = np.array([class_id[x] for x in labels], dtype=int)
    model = TinyMLP(X.shape[1], len(classes)).fit(X, y)
    probabilities = model.predict_proba(X)
    predictions = {}
    for book, probs in zip(records, probabilities):
        idx = int(np.argmax(probs))
        predictions[book.id] = (classes[idx], float(probs[idx]))
    return predictions, {"model": "Two-hidden-layer feed-forward neural network (48, 24 units)", "training_records": len(records), "classes": classes, "features": int(X.shape[1]), "epochs": 450, "note": "Trained on the current LibriQ catalog metadata; this small demonstration dataset is not an independent benchmark."}


def build_facts(books, predictions, interest_terms):
    facts = set()
    for b in books:
        facts.add(("book", b.id)); facts.add(("copies", b.id, int(b.available_copies)))
        if b.available_copies > 0: facts.add(("positive", int(b.available_copies)))
        if b.available_copies > 0: facts.add(("available", b.id))
        else: facts.add(("unavailable", b.id))
        pred = predictions.get(b.id)
        if pred:
            genre, confidence = pred
            facts.add(("predicted_genre", b.id, genre, round(confidence, 4)))
            facts.add(("confidence_at_least", round(confidence, 4), 0.55)) if confidence >= .55 else facts.add(("confidence_below", round(confidence, 4), .55))
            facts.add(("confidence_at_least", round(confidence, 4), .35)) if confidence >= .35 else None
    # Query terms are mapped to known catalog genres/topics to form explicit reader-interest facts.
    genre_names = sorted({b.genre.strip().lower() for b in books})
    aliases = {"ai":"artificial intelligence", "ml":"artificial intelligence", "tech":"programming", "python":"programming", "coding":"programming", "novel":"fiction", "books":"fiction"}
    terms = set(t.strip().lower() for t in interest_terms if t.strip())
    terms |= {aliases[t] for t in list(terms) if t in aliases}
    for genre in genre_names:
        if any(term in genre or genre in term for term in terms):
            facts.add(("student_interested", "reader", genre))
    # If a query asks for broad AI/technology, map to related catalog classes.
    if any(t in terms for t in ("artificial intelligence", "machine learning", "deep learning")):
        for g in genre_names:
            if g in ("artificial intelligence", "computer science", "data science", "programming"):
                facts.add(("student_interested", "reader", g))
    if not any(f[0] == "student_interested" for f in facts):
        for g in genre_names:
            if any(t in g for t in terms): facts.add(("student_interested", "reader", g))
    return facts


def run_neuro_symbolic(books, query, mode="forward", enabled_rule_ids=None):
    predictions, model_info = predict_books(books)
    tokens = re.findall(r"[a-zA-Z][a-zA-Z ]{1,}", query.lower())
    stop = {"recommend","recommendation","books","book","about","please","show","find","want","read","some","for","me","the","and","with","learn","suggest","interested","in"}
    terms = [t.strip() for t in re.split(r"[,;]", query.lower()) if t.strip()]
    words = [w for w in re.findall(r"[a-z]{3,}", query.lower()) if w not in stop]
    if re.search(r"\bai\b", query.lower()): words.extend(["artificial", "intelligence"])
    if re.search(r"\bml\b", query.lower()): words.extend(["machine", "learning"])
    interests = list(dict.fromkeys(terms + words))
    facts = build_facts(books, predictions, interests)
    active_rules = RULES if enabled_rule_ids is None else [rule for i, rule in enumerate(RULES) if i in set(enabled_rule_ids)]
    closure, forward_trace = forward_chain(facts, active_rules)
    recs = sorted([f[1] for f in closure if f[0] == "recommend" and f[1] == "reader"])
    # recommended tuple shape is ('recommend', reader, book_id)
    recs = sorted({f[2] for f in closure if f[0] == "recommend" and len(f) == 3})
    trace = forward_trace
    if mode == "backward":
        candidates = []
        for b in books:
            goal = ("recommend", "reader", b.id)
            ok, proof = backward_prove(goal, facts, rules=active_rules)
            if ok: candidates.append(b.id); trace.extend(proof)
        recs = candidates
    by_id = {b.id:b for b in books}
    results = []
    for bid in recs:
        b = by_id.get(bid)
        if not b: continue
        genre, conf = predictions.get(bid, (b.genre.lower(), 0.0))
        results.append({"id":b.id,"title":b.title,"author":b.author,"actual_genre":b.genre,"predicted_genre":genre,"confidence":round(conf,3),"available_copies":b.available_copies})
    # Include a useful diagnostic if no symbolic recommendation could be proven.
    if not results:
        diagnostic = "No recommendation could be proven from the current neural facts and logical rules. Try a catalog genre such as Programming, Fiction, Science or Artificial Intelligence."
    else:
        diagnostic = f"{len(results)} recommendation(s) were derived by the {mode}-chaining inference engine."
    return {"query":query,"mode":mode,"rule_count":len(active_rules),"fact_count":len(facts),"derived_fact_count":len(closure)-len(facts),"results":results,"trace":trace[:80],"model":model_info,"diagnostic":diagnostic,"sample_facts":[list(f) for f in sorted(facts,key=str)[:25]]}


def describe_rules():
    """Return a JSON-safe readable representation of the executable Horn clauses."""
    return [{"head": str(head), "body": [str(atom) for atom in body]} for head, body in RULES]


def evaluate_catalog_model(books):
    """Evaluate on a held-out split where class counts permit; never report train accuracy as test accuracy."""
    from collections import Counter
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
    records = list(books)
    labels = [str(b.genre).strip().lower() for b in records]
    counts = Counter(labels)
    if len(records) < 8 or len(counts) < 2 or min(counts.values()) < 2:
        return {"status": "insufficient_data", "message": "A meaningful held-out evaluation needs at least 8 books, at least 2 genres, and at least 2 labelled examples in every genre. Add more labelled catalogue records and try again.", "records": len(records), "class_counts": dict(counts)}
    texts = [f"{b.title} {b.author} {b.description or ''}" for b in records]
    classes = sorted(counts)
    class_id = {name:i for i,name in enumerate(classes)}
    y = np.array([class_id[x] for x in labels], dtype=int)
    test_count = max(len(classes), int(round(len(records) * .25)))
    test_count = min(test_count, len(records) - len(classes))
    try:
        train_idx, test_idx = train_test_split(np.arange(len(records)), test_size=test_count, random_state=42, stratify=y)
    except ValueError:
        return {"status":"insufficient_data", "message":"The current class distribution cannot form a stratified hold-out split. Add more examples for minority genres.", "records":len(records), "class_counts":dict(counts)}
    # Fit text vocabulary on training rows only to avoid vocabulary leakage from the test set.
    vectorizer = TfidfVectorizer(ngram_range=(1,2), max_features=350, sublinear_tf=True)
    X_train = vectorizer.fit_transform([texts[i] for i in train_idx]).toarray().astype(np.float64)
    X_test = vectorizer.transform([texts[i] for i in test_idx]).toarray().astype(np.float64)
    y_train, y_test = y[train_idx], y[test_idx]
    model = TinyMLP(X_train.shape[1], len(classes), seed=42).fit(X_train, y_train, epochs=450)
    pred = np.argmax(model.predict_proba(X_test), axis=1)
    precision, recall, f1, _ = precision_recall_fscore_support(y_test, pred, average="macro", zero_division=0)
    return {"status":"evaluated", "train_records":len(y_train), "test_records":len(y_test), "classes":classes,
            "metrics":{"accuracy":float(accuracy_score(y_test,pred)),"precision":float(precision),"recall":float(recall),"f1":float(f1)},
            "confusion_matrix":confusion_matrix(y_test,pred,labels=list(range(len(classes)))).tolist(),
            "note":"Held-out split of the current catalogue. With a small, self-curated dataset, these metrics are illustrative and should not be treated as production generalization evidence."}

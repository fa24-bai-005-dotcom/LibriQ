from datetime import date, timedelta
from pathlib import Path
import re
import shutil
import subprocess
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_, inspect, text

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{BASE_DIR / 'libriq.db'}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    author = db.Column(db.String(120), nullable=False)
    genre = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, default="")
    total_copies = db.Column(db.Integer, default=1)
    available_copies = db.Column(db.Integer, default=1)
    year = db.Column(db.Integer, default=2024)
    cover_url = db.Column(db.String(500), default="")

    def as_dict(self):
        return {key: getattr(self, key) for key in (
            "id", "title", "author", "genre", "description",
            "total_copies", "available_copies", "year", "cover_url"
        )}


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    interests = db.Column(db.String(300), default="Programming, Fiction")


class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("book.id"), nullable=False)
    issue_date = db.Column(db.String(20), nullable=False)
    due_date = db.Column(db.String(20), nullable=False)
    returned = db.Column(db.Boolean, default=False)
    student = db.relationship("Student")
    book = db.relationship("Book")


class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("book.id"), nullable=False)
    status = db.Column(db.String(30), default="Waiting")
    created_at = db.Column(db.String(20), default=lambda: date.today().isoformat())
    student = db.relationship("Student")
    book = db.relationship("Book")


def seed_database():
    # Keep existing records and add the expanded starter collection only once per title.
    demo_books = [
        ("Clean Code", "Robert C. Martin", "Programming", "Readable, maintainable software design and clean coding practices.", 5, 4, 2008, "9780132350884"),
        ("Python Programming", "John Zelle", "Programming", "Programming fundamentals, problem solving and Python concepts.", 8, 7, 2016, "9781590282755"),
        ("Machine Learning", "Tom M. Mitchell", "Artificial Intelligence", "Foundations of machine learning algorithms and intelligent systems.", 4, 3, 1997, "9780070428072"),
        ("Deep Learning", "Ian Goodfellow", "Artificial Intelligence", "Neural networks, representation learning and deep learning methods.", 3, 3, 2016, "9780262035613"),
        ("The Silent Patient", "Alex Michaelides", "Fiction", "A psychological mystery novel about a painter and a therapist.", 6, 6, 2019, "9781250301697"),
        ("A Brief History of Time", "Stephen Hawking", "Science", "An accessible exploration of cosmology, space, time and the universe.", 4, 4, 1988, "9780553380163"),
        ("Data Science Handbook", "Jake VanderPlas", "Data Science", "Practical data analysis, statistics and scientific Python.", 5, 5, 2016, "9781491912058"),
        ("Atomic Habits", "James Clear", "Personal Development", "A practical guide to building habits and improving daily systems.", 5, 5, 2018, "9780735211292"),
        ("Algorithms Unlocked", "Thomas H. Cormen", "Programming", "An approachable introduction to algorithms and computational thinking.", 3, 3, 2013, "9780262518802"),
        ("Artificial Intelligence: A Modern Approach", "Stuart Russell and Peter Norvig", "Artificial Intelligence", "A broad introduction to intelligent agents and AI methods.", 4, 4, 2020, "9780134610993"),
        ("The Hobbit", "J. R. R. Tolkien", "Fiction", "A fantasy adventure through a world of dwarves, dragons and discovery.", 5, 5, 1937, "9780547928227"),
        ("The Design of Everyday Things", "Don Norman", "Design", "A guide to human-centered design and everyday usability.", 2, 2, 2013, "9780465050659"),
        ("Hands-On Machine Learning", "Aurélien Géron", "Artificial Intelligence", "Practical machine learning with scikit-learn, Keras and TensorFlow.", 4, 4, 2022, "9781098125974"),
        ("The Pragmatic Programmer", "David Thomas and Andrew Hunt", "Programming", "Practical techniques for becoming a better software developer.", 3, 3, 2019, "9780135957059"),
        ("Introduction to Algorithms", "Thomas H. Cormen et al.", "Programming", "A comprehensive reference to algorithm design and analysis.", 3, 3, 2022, "9780262046305"),
        ("The Psychology of Money", "Morgan Housel", "Personal Development", "Timeless lessons about wealth, behaviour and financial decisions.", 4, 4, 2020, "9780857197689"),
        ("Sapiens", "Yuval Noah Harari", "History", "A sweeping history of humankind and the stories societies create.", 3, 3, 2015, "9780062316097"),
        ("Cosmos", "Carl Sagan", "Science", "A journey through astronomy, science and humanity's place in the universe.", 3, 3, 1980, "9780345539434"),
        ("The Alchemist", "Paulo Coelho", "Fiction", "A philosophical tale about following dreams and finding purpose.", 5, 5, 1988, "9780062315007"),
        ("Designing Data-Intensive Applications", "Martin Kleppmann", "Data Science", "Reliable, scalable and maintainable systems for data-intensive applications.", 2, 2, 2017, "9781449373320"),
        ("Eloquent JavaScript", "Marijn Haverbeke", "Programming", "A modern introduction to JavaScript, programming and browser environments.", 3, 3, 2018, "9781593279509"),
        ("The Code Book", "Simon Singh", "Science", "The history and science of codes, ciphers and cryptography.", 2, 2, 1999, "9780385495325"),
        ("Thinking, Fast and Slow", "Daniel Kahneman", "Psychology", "How two systems of thought shape judgement and decision-making.", 3, 3, 2011, "9780374533557"),
        ("The Lean Startup", "Eric Ries", "Business", "A method for building products through experimentation and validated learning.", 2, 2, 2011, "9780307887894"),
        ("A Thousand Splendid Suns", "Khaled Hosseini", "Fiction", "A moving story of friendship, family and resilience in Afghanistan.", 3, 3, 2007, "9781594483073"),
        ("Pattern Recognition and Machine Learning", "Christopher M. Bishop", "Artificial Intelligence", "A mathematical introduction to statistical pattern recognition.", 2, 2, 2006, "9780387310732"),
        ("The Little Prince", "Antoine de Saint-Exupéry", "Fiction", "A poetic novella about friendship, imagination and seeing with the heart.", 4, 4, 1943, "9780156012195"),
        ("Ikigai", "Héctor García and Francesc Miralles", "Personal Development", "An exploration of purpose, daily rituals and the Japanese concept of ikigai.", 3, 3, 2016, "9780143130727"),
        ("Database System Concepts", "Abraham Silberschatz et al.", "Computer Science", "Core principles of database design, transactions and query processing.", 2, 2, 2019, "9780078022159"),
        ("Computer Networking: A Top-Down Approach", "James Kurose and Keith Ross", "Computer Science", "A layered, practical introduction to modern computer networks.", 2, 2, 2021, "9780136681557"),
    ]
    for row in demo_books:
        isbn = row[7]
        cover = f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg"
        existing = Book.query.filter_by(title=row[0]).first()
        if existing:
            if not existing.cover_url:
                existing.cover_url = cover
        else:
            db.session.add(Book(title=row[0], author=row[1], genre=row[2], description=row[3],
                                total_copies=row[4], available_copies=row[5], year=row[6], cover_url=cover))
    if not Student.query.first():
        db.session.add(Student(name="Library Demo Student", interests="Programming, Artificial Intelligence, Data Science"))
    db.session.commit()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/books")
def get_books():
    search = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    query = Book.query
    if search:
        term = f"%{search}%"
        query = query.filter(or_(Book.title.ilike(term), Book.author.ilike(term),
                                 Book.genre.ilike(term), Book.description.ilike(term)))
    if genre:
        query = query.filter_by(genre=genre)
    return jsonify([book.as_dict() for book in query.order_by(Book.title).all()])


@app.post("/api/books")
def add_book():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    author = str(data.get("author", "")).strip()
    genre = str(data.get("genre", "")).strip()
    if not title or not author or not genre:
        return jsonify(error="Title, author and genre are required."), 400
    try:
        copies = max(1, int(data.get("total_copies", 1)))
        year = int(data.get("year", date.today().year))
    except (TypeError, ValueError):
        return jsonify(error="Copies and year must be valid numbers."), 400
    book = Book(title=title, author=author, genre=genre,
                description=str(data.get("description", "")).strip(),
                total_copies=copies, available_copies=copies, year=year)
    db.session.add(book)
    db.session.commit()
    return jsonify(book.as_dict()), 201


@app.get("/api/stats")
def get_stats():
    return jsonify({
        "total_books": db.session.query(db.func.sum(Book.total_copies)).scalar() or 0,
        "available": db.session.query(db.func.sum(Book.available_copies)).scalar() or 0,
        "active_loans": Loan.query.filter_by(returned=False).count(),
        "students": Student.query.count(),
        "reservations": Reservation.query.filter_by(status="Waiting").count()
    })


@app.get("/api/students")
def get_students():
    return jsonify([{"id": s.id, "name": s.name, "interests": s.interests}
                    for s in Student.query.order_by(Student.name).all()])


@app.get("/api/loans")
def get_loans():
    loans = Loan.query.order_by(Loan.id.desc()).all()
    return jsonify([{
        "id": loan.id, "student": loan.student.name, "book": loan.book.title,
        "issue_date": loan.issue_date, "due_date": loan.due_date,
        "returned": loan.returned
    } for loan in loans])


@app.post("/api/issue")
def issue_book():
    data = request.get_json(silent=True) or {}
    try:
        student_id = int(data.get("student_id", 0))
        book_id = int(data.get("book_id", 0))
    except (TypeError, ValueError):
        return jsonify(error="Select a valid student and book."), 400

    student, book = db.session.get(Student, student_id), db.session.get(Book, book_id)
    if not student or not book:
        return jsonify(error="Student or book was not found."), 404
    if book.available_copies < 1:
        return jsonify(error="This book is currently unavailable. You can reserve it."), 409
    active_count = Loan.query.filter_by(student_id=student_id, returned=False).count()
    if active_count >= 3:
        return jsonify(error="Borrowing limit reached: three active books per student."), 409

    loan = Loan(student_id=student_id, book_id=book_id,
                issue_date=date.today().isoformat(),
                due_date=(date.today() + timedelta(days=14)).isoformat())
    book.available_copies -= 1
    db.session.add(loan)
    db.session.commit()
    return jsonify(message=f"{book.title} issued successfully. Due date: {loan.due_date}."), 201


@app.post("/api/return/<int:loan_id>")
def return_book(loan_id):
    loan = db.session.get(Loan, loan_id)
    if not loan:
        return jsonify(error="Loan record not found."), 404
    if loan.returned:
        return jsonify(error="This book has already been returned."), 409
    loan.returned = True
    loan.book.available_copies = min(loan.book.total_copies, loan.book.available_copies + 1)
    db.session.commit()
    return jsonify(message=f"{loan.book.title} returned successfully.")


@app.post("/api/reserve")
def reserve_book():
    data = request.get_json(silent=True) or {}
    try:
        student_id, book_id = int(data.get("student_id", 0)), int(data.get("book_id", 0))
    except (TypeError, ValueError):
        return jsonify(error="Select a valid student and book."), 400
    student, book = db.session.get(Student, student_id), db.session.get(Book, book_id)
    if not student or not book:
        return jsonify(error="Student or book was not found."), 404
    if book.available_copies > 0:
        return jsonify(error="This book is available. Issue it instead of reserving."), 409
    existing = Reservation.query.filter_by(student_id=student_id, book_id=book_id,
                                           status="Waiting").first()
    if existing:
        return jsonify(error="You already have an active reservation for this book."), 409
    reservation = Reservation(student_id=student_id, book_id=book_id)
    db.session.add(reservation)
    db.session.commit()
    return jsonify(message="Reservation added to the waiting list."), 201


@app.get("/api/recommendations/<int:student_id>")
def recommendations(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        return jsonify(error="Student not found."), 404
    books = [b.as_dict() for b in Book.query.all()]
    from ml.recommender import recommend
    return jsonify(recommend(student.interests, books))


@app.get("/api/knowledge")
def knowledge():
    """Build a live catalogue ontology graph with book, genre and topic entities."""
    books = Book.query.order_by(Book.title).all()
    nodes, edges, seen_nodes, seen_edges = [], [], set(), set()
    def add_node(node_id, label, kind):
        if node_id not in seen_nodes:
            seen_nodes.add(node_id)
            nodes.append({"data": {"id": node_id, "label": label, "kind": kind}})
    def add_edge(source, target, relation):
        edge_id = f"{source}:{relation}:{target}"
        if edge_id not in seen_edges:
            seen_edges.add(edge_id)
            edges.append({"data": {"id": edge_id, "source": source, "target": target, "label": relation}})
    topic_aliases = {
      "artificial intelligence": ["artificial intelligence", "machine learning", "deep learning", "intelligent agents"],
      "programming": ["programming", "python", "algorithms", "software", "code", "javascript"],
      "science": ["science", "cosmos", "physics", "space", "time", "astronomy"],
      "personal development": ["habits", "personal development", "growth", "psychology"],
      "data science": ["data science", "data", "statistics", "analytics"],
      "computer science": ["computer science", "networking", "database", "computer networks"]
    }
    for b in books:
        bid = f"book-{b.id}"
        genre_id = "genre-" + re.sub(r"[^a-z0-9]+", "-", b.genre.lower()).strip("-")
        add_node(bid, b.title, "book")
        add_node(genre_id, b.genre, "genre")
        add_edge(bid, genre_id, "belongs_to_genre")
        text_blob = f"{b.title} {b.genre} {b.description or ''}".lower()
        for topic, terms in topic_aliases.items():
            if any(term in text_blob for term in terms):
                topic_id = "topic-" + re.sub(r"[^a-z0-9]+", "-", topic).strip("-")
                add_node(topic_id, topic.title(), "topic")
                add_edge(bid, topic_id, "covers_topic")
    # Explicit prerequisite relationships used by the learning-path demonstration.
    prereqs = [("Python Programming", "Machine Learning"), ("Machine Learning", "Deep Learning"),
               ("Algorithms Unlocked", "Clean Code"), ("Python Programming", "Data Science Handbook")]
    title_ids = {b.title.lower(): f"book-{b.id}" for b in books}
    for left, right in prereqs:
        if left.lower() in title_ids and right.lower() in title_ids:
            add_edge(title_ids[left.lower()], title_ids[right.lower()], "prerequisite_for")
    return jsonify(nodes=nodes, edges=edges, node_count=len(nodes), edge_count=len(edges))


@app.get("/api/analytics")
def analytics():
    genre_rows = db.session.query(Book.genre, db.func.sum(Book.total_copies)).group_by(Book.genre).all()
    return jsonify({"genres": [{"genre": g, "copies": count} for g, count in genre_rows],
                    "loans": Loan.query.count(),
                    "reservations": Reservation.query.count()})


@app.post("/api/knowledge/query")
def run_knowledge_query():
    data = request.get_json(silent=True) or {}
    raw = str(data.get("query", "")).strip()
    if not raw:
        return jsonify(error="Write a query first."), 400
    q = raw.lower().replace("?-", "").strip().rstrip(".")
    books = Book.query.order_by(Book.title).all()
    # Friendly Prolog-inspired query language, evaluated against live SQLite records.
    genre_match = __import__("re").search(r"(?:genre|books?\s+about|books?\s+in)\s*\(?(?:book\s*,\s*)?['\"]?([a-zA-Z &-]+)", q)
    if "unavailable" in q or "out_of_stock" in q:
        results = [b for b in books if b.available_copies <= 0]
        rule = "unavailable(Book)"
    elif "available" in q or "availability" in q:
        results = [b for b in books if b.available_copies > 0]
        rule = "available(Book)"
    elif "author" in q:
        import re
        match = re.search(r"author\s*\([^,]*,\s*['\"]?([^)'\"]+)", q)
        term = match.group(1).strip() if match else q.split("author", 1)[-1].strip(" ()'\"")
        results = [b for b in books if term and term in b.author.lower()]
        rule = "author(Book, Author)"
    elif genre_match:
        term = genre_match.group(1).strip().strip(" '\"").lower()
        results = [b for b in books if term in b.genre.lower() or term in b.title.lower()]
        rule = "genre(Book, Genre)"
    elif any(word in q for word in ("recommend", "suggest", "interest", "programming", "python", "ai", "machine learning")):
        terms = [w for w in q.replace("recommend", "").replace("suggest", "").split() if len(w) > 2 and not w.startswith("student") and w not in {"book", "books", "for", "me", "the", "interest", "interested", "show", "find", "student"}]
        if not terms:
            student = Student.query.first()
            terms = [part.strip().lower() for part in (student.interests if student else "").split(",") if part.strip()]
        results = [b for b in books if b.available_copies > 0 and any(t in (b.title + " " + b.genre + " " + b.description).lower() for t in terms)]
        rule = "recommend(Student, Book) :- interest(Student, Topic), related(Book, Topic), available(Book)"
    elif "count" in q or "how many" in q or "total" in q:
        return jsonify(query=raw, count=len(books), answers=[{"answer": f"The library currently contains {len(books)} distinct titles and {sum(b.total_copies for b in books)} copies."}], rule="count_books(Total)", explanation="Counted the current book records in the LibriQ database.")
    else:
        words = [w for w in q.replace("?", "").split() if len(w) > 2 and w not in {"find", "show", "book", "books", "tell", "about", "what", "which", "the", "are", "for"}]
        results = [b for b in books if any(w in (b.title + " " + b.author + " " + b.genre + " " + b.description).lower() for w in words)]
        rule = "search(Book, Term)"
    return jsonify(query=raw, count=len(results), rule=rule,
                   explanation="The query was matched against the live LibriQ knowledge records.",
                   answers=[{"title":b.title,"author":b.author,"genre":b.genre,"available":b.available_copies,"year":b.year} for b in results[:12]])


@app.post("/api/krr/lab")
def krr_lab():
    """Small, transparent KRR teaching labs evaluated against the live catalog."""
    import re
    data = request.get_json(silent=True) or {}
    module = str(data.get("module", "facts")).strip().lower()
    prompt = str(data.get("query", "")).strip()
    if not prompt:
        return jsonify(error="Enter a query or goal first."), 400
    books = Book.query.order_by(Book.title).all()
    available = [b for b in books if b.available_copies > 0]
    def rows(items, limit=8):
        return [{"title": b.title, "author": b.author, "genre": b.genre,
                 "available": b.available_copies, "total": b.total_copies,
                 "year": b.year} for b in items[:limit]]
    def find_term(text):
        text = text.lower().strip(' .\'"')
        return [b for b in books if text and text in (b.title + " " + b.author + " " + b.genre + " " + (b.description or "")).lower()]

    title = "KRR demonstration"
    explanation = []
    result = []
    if module == "facts":
        title = "Knowledge facts and predicates"
        term = re.sub(r"^(show|find|inspect)\s+(facts|fact|details)\s+(about|for)\s+", "", prompt, flags=re.I).strip()
        matches = find_term(term) if term else books[:5]
        result = rows(matches)
        explanation = ["Vocabulary: book(Title, Author, Genre, AvailableCopies).",
                       f"Database lookup matched {len(matches)} record(s).",
                       "Each returned row is a ground fact: all arguments have concrete values."]
    elif module == "production":
        title = "Production rules and conflict resolution"
        eligible = [b for b in books if b.available_copies > 0]
        programming = [b for b in eligible if any(k in (b.genre + " " + b.title + " " + (b.description or "")).lower() for k in ("program", "python", "algorithm", "computer"))]
        ai = [b for b in eligible if any(k in (b.genre + " " + b.title + " " + (b.description or "")).lower() for k in ("artificial intelligence", "machine learning", "deep learning"))]
        result = rows(programming + [b for b in ai if b not in programming])
        explanation = ["Rule R1: IF available_copies > 0 THEN available(Book).",
                       "Rule R2: IF available(Book) AND programming_topic(Book) THEN recommend(Book, ProgrammingReader).",
                       "Rule R3: IF available(Book) AND AI_topic(Book) THEN recommend(Book, AIReader).",
                       f"Working memory: {len(eligible)} books satisfy availability; {len(result)} candidate(s) matched topic rules.",
                       "Conflict resolution: matching candidates are deduplicated; more specific topic matches are listed first."]
    elif module == "frames":
        title = "Frames and inheritance network"
        categories = {}
        for b in books:
            categories.setdefault(b.genre, []).append(b)
        result = [{"frame": g, "is_a": "LibraryBook", "inherited_properties": ["has_title", "has_author", "has_availability", "belongs_to_collection"], "instances": len(items), "examples": [x.title for x in items[:3]]} for g, items in sorted(categories.items())]
        explanation = ["Frame: LibraryBook has slots title, author, genre, year and availability.",
                       "Genre frames inherit the general LibraryBook slots.",
                       "A specific book instance inherits the slots of its genre frame; local values override defaults."]
    elif module == "defaults":
        title = "Default and closed-world reasoning"
        match = find_term(prompt)
        book = match[0] if match else (books[0] if books else None)
        if book:
            is_available = book.available_copies > 0
            result = [{"book": book.title, "default_conclusion": "normally borrowable" if is_available else "normally borrowable (default only)",
                       "observed_fact": f"available_copies = {book.available_copies}",
                       "final_conclusion": "borrowable" if is_available else "not borrowable",
                       "exception": None if is_available else "No available copies; the exception defeats the default."}]
        explanation = ["Default rule: normally, a catalogued book may be borrowed.",
                       "Exception: if available_copies = 0, conclude not_borrowable.",
                       "Closed-world assumption for this demo: a missing catalog fact is treated as unknown/not recorded, not as proof that the real-world fact is false.",
                       "This is nonmonotonic: adding an unavailable/issued fact can retract the earlier default conclusion."]
    elif module == "fol":
        title = "First-order logic query lab"
        q = prompt.lower()
        if "forall" in q or "all books" in q or "every book" in q:
            truth = all(b.total_copies >= b.available_copies for b in books)
            result = [{"formula": "∀x (Book(x) → TotalCopies(x) ≥ AvailableCopies(x))", "satisfied": truth, "domain_size": len(books)}]
            explanation = ["Universal quantifier: test the formula for every book in the current finite catalog.", "Predicate symbols: Book(x), TotalCopies(x), AvailableCopies(x)."]
        elif "exists" in q or "some book" in q or "any book" in q:
            found = [b for b in books if b.available_copies > 0]
            result = [{"formula": "∃x (Book(x) ∧ Available(x))", "satisfied": bool(found), "witnesses": [b.title for b in found[:5]]}]
            explanation = ["Existential quantifier: a single witness is enough to satisfy the formula.", "Available(x) is represented by AvailableCopies(x) > 0."]
        else:
            term = re.sub(r"^(is|find|does)\s+", "", prompt, flags=re.I).strip(" ?.")
            matches = find_term(term)
            result = [{"predicate": "Book(x)", "satisfied": bool(matches), "matching_constants": [b.title for b in matches[:5]]}]
            explanation = ["FOL domain: the books currently stored in the LibriQ catalog.", "This teaching interface evaluates a bounded set of catalog predicates, not arbitrary unrestricted FOL syntax."]
    elif module == "proof":
        title = "Unification, Horn clauses and resolution trace"
        term = re.sub(r"^(prove|resolve|is)\s+", "", prompt, flags=re.I).strip(" ?.")
        matches = find_term(term)
        result = rows(matches)
        explanation = ["Horn clause: available(X) :- book(X), copies_available(X, N), N > 0.",
                       "Goal: book(X), copies_available(X, N), N > 0.",
                       f"Unification binds X to {len(matches)} matching catalog constant(s).",
                       "Resolution step: the goal is reduced using the body of the Horn clause; a matching fact closes the proof.",
                       "This is an explanatory bounded proof trace; full SLD resolution is provided by the separate Prolog program when run in SWI-Prolog."]
    elif module == "chaining":
        title = "Forward and backward chaining"
        topic = re.sub(r"^(trace|explain|recommend|find)\s+", "", prompt, flags=re.I).strip(" ?.").lower()
        topic_matches = [b for b in available if topic and topic in (b.title + " " + b.genre + " " + (b.description or "")).lower()]
        if not topic_matches:
            topic_matches = [b for b in available if any(w in (b.title + " " + b.genre + " " + (b.description or "")).lower() for w in re.findall(r"[a-z]{4,}", topic))]
        result = rows(topic_matches)
        explanation = ["Forward chaining (data-driven): start with Book facts, derive Available(Book), then derive TopicMatch(Book).",
                       "Backward chaining (goal-driven): start with Recommend(Book), then ask whether TopicMatch(Book) and Available(Book) can be proved.",
                       f"The live catalog supplies {len(topic_matches)} matching goal solution(s)."]
    elif module == "bayes":
        title = "Bayesian-style evidence weighting"
        tokens = [w for w in re.findall(r"[a-z]{3,}", prompt.lower()) if w not in {"the", "and", "for", "book", "books", "about", "recommend", "suggest", "please", "show", "find", "want", "learn"}]
        scored = []
        for b in available:
            text_blob = (b.title + " " + b.genre + " " + (b.description or "")).lower()
            hits = sum(1 for t in tokens if t in text_blob)
            if hits:
                confidence = round(min(.96, .35 + .18 * hits + (.08 if b.genre.lower() in " ".join(tokens) else 0)), 2)
                scored.append((confidence, b))
        scored.sort(key=lambda x: x[0], reverse=True)
        result = [{"title": b.title, "genre": b.genre, "evidence_matches": sum(1 for t in tokens if t in (b.title + " " + b.genre + " " + (b.description or "")).lower()), "demo_confidence_score": conf} for conf, b in scored[:6]]
        explanation = ["Evidence: words from the reader's request matched title, genre and description features.",
                       "The displayed score is a transparent heuristic confidence score for this demo, not a calibrated probability or a trained Bayesian network.",
                       "A full Bayesian network can be added later with conditional probability tables and learned priors."]
    elif module == "description":
        title = "Description logic and subsumption"
        hierarchy = {"Book": ["FictionBook", "NonFictionBook"], "NonFictionBook": ["TechnologyBook", "ScienceBook", "HistoryBook"], "TechnologyBook": ["ProgrammingBook", "ArtificialIntelligenceBook"]}
        result = [{"class": parent, "subclasses": children, "subsumes": children} for parent, children in hierarchy.items()]
        explanation = ["TBox: defines class relationships such as ProgrammingBook ⊑ TechnologyBook ⊑ NonFictionBook ⊑ Book.",
                       "ABox: individual catalog records are instances of the relevant genre classes.",
                       "Subsumption lets the system infer membership in a parent class from membership in a subclass."]
    elif module == "asp":
        title = "Answer-set style selection constraints"
        candidates = available
        requested = re.findall(r"[a-z]{3,}", prompt.lower())
        candidates = [b for b in candidates if not requested or any(t in (b.title + " " + b.genre + " " + (b.description or "")).lower() for t in requested)]
        selected = candidates[:3]
        result = [{"selected_books": [b.title for b in selected], "constraints_satisfied": len(selected) > 0 and len(selected) <= 3,
                   "all_available": all(b.available_copies > 0 for b in selected), "selection_size": len(selected)}]
        explanation = ["Choice rule (illustrative ASP): 1 { selected(B) : candidate(B) } 3.",
                       "Constraint: selected(B) implies available(B).", "Objective: return up to three catalog candidates satisfying availability and topic filters.",
                       "This Python demonstration evaluates the constraints; it is not a Clingo solver execution or a computed stable-model enumeration."]
    elif module == "strips":
        title = "STRIPS / situation-calculus borrowing plan"
        match = find_term(prompt)
        book = next((b for b in match if b.available_copies > 0), None)
        if book:
            result = [{"goal": f"student_has({book.title})", "plan": ["select_student", f"check_available({book.title})", f"issue({book.title})", f"update_available_copies({book.available_copies - 1})"], "preconditions": ["student_exists", "book_exists", "available_copies > 0", "active_loans < 3"], "effect": "A loan record is created and one available copy is consumed."}]
        else:
            result = [{"goal": "student_has(book)", "plan": [], "blocked": "No matching available book was found. Try a title that is available."}]
        explanation = ["Initial state: student registered; book in catalog; availability count known.",
                       "Action issue(Book): preconditions must hold before execution.",
                       "Goal state: a loan exists for the student and the selected book.",
                       "This lab previews the plan; it does not create a real loan. Use the Issue Book form to commit a transaction."]
    elif module == "hybrid":
        title = "Hybrid reasoning pipeline"
        tokens = [w for w in re.findall(r"[a-z]{3,}", prompt.lower()) if w not in {"the", "and", "for", "book", "books", "recommend", "suggest", "please", "want", "about"}]
        scored = []
        for b in available:
            blob = (b.title + " " + b.author + " " + b.genre + " " + (b.description or "")).lower()
            hits = sum(t in blob for t in tokens)
            if hits:
                score = round(min(100, 45 + hits * 15 + (10 if b.available_copies > 0 else 0)), 1)
                scored.append((score, b))
        scored.sort(key=lambda x: x[0], reverse=True)
        result = [{"title": b.title, "author": b.author, "hybrid_match_score": score, "rule_check": "available" if b.available_copies else "unavailable", "evidence": "matched " + ", ".join(t for t in tokens if t in (b.title + " " + b.author + " " + b.genre + " " + (b.description or "")).lower())} for score, b in scored[:6]]
        explanation = ["Stage 1 — symbolic filter: discard unavailable titles.",
                       "Stage 2 — content evidence: compare request terms with book metadata.",
                       "Stage 3 — rule validation: retain only records satisfying the availability rule.",
                       "Stage 4 — ranked output: combine rule eligibility and metadata matches into a transparent demo score."]
    else:
        return jsonify(error="Unknown KRR concept module."), 400
    return jsonify(module=module, title=title, explanation=explanation, results=result, result_count=len(result))


@app.post("/api/neuro-symbolic")
def neuro_symbolic_reasoning():
    """Run a catalog-trained neural classifier and a real Horn-clause inference pass."""
    data = request.get_json(silent=True) or {}
    query = str(data.get("query", "")).strip()
    mode = str(data.get("mode", "forward")).strip().lower()
    if not query:
        return jsonify(error="Enter a topic or recommendation query."), 400
    if mode not in {"forward", "backward"}:
        return jsonify(error="Choose forward or backward chaining."), 400
    from ml.neuro_symbolic import run_neuro_symbolic
    books = Book.query.order_by(Book.id).all()
    from ml.neuro_symbolic import RULES
    result = run_neuro_symbolic(books, query, mode, _enabled_rule_ids(len(RULES)))
    # Add human-readable book names to the symbolic proof trace.
    title_by_id = {b.id: b.title for b in books}
    result["book_names"] = {str(k): v for k, v in title_by_id.items()}
    return jsonify(result)


@app.post("/api/assistant")
def library_assistant():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify(error="Type a question for the LibriQ assistant."), 400
    q = message.lower()
    books = Book.query.all()
    terms = [w for w in __import__("re").findall(r"[a-zA-Z]{3,}", q) if w not in {"the", "and", "for", "with", "about", "book", "books", "want", "need", "recommend", "suggest", "please", "show", "find", "give", "some", "what", "which", "that", "from", "have", "like", "read", "looking"}]
    if "ai" in q and "artificial" not in terms:
        terms.extend(["artificial", "intelligence"])
    if "ml" in q and "machine" not in terms:
        terms.extend(["machine", "learning"])
    if any(w in q for w in ("how many", "total books", "collection size", "how large")):
        total = sum(b.total_copies for b in books)
        return jsonify(answer=f"LibriQ currently has {len(books)} different titles and {total} total copies in its catalog.", recommendations=[])
    if any(w in q for w in ("available", "in stock", "can borrow")):
        matches = [b for b in books if b.available_copies > 0 and (not terms or any(t in (b.title + " " + b.genre + " " + b.description).lower() for t in terms))]
        answer = f"I found {len(matches)} available title(s) that match your request." if matches else "I couldn't find an available title matching those words. Try a genre such as Programming, Fiction or Science."
    else:
        matches = [b for b in books if any(t in (b.title + " " + b.author + " " + b.genre + " " + b.description).lower() for t in terms)]
        if not matches:
            matches = [b for b in books if b.available_copies > 0 and any(g in q for g in b.genre.lower().split())]
        matches.sort(key=lambda b: (b.available_copies > 0, sum(t in (b.title + " " + b.genre + " " + b.description).lower() for t in terms)), reverse=True)
        answer = (f"Based on the topics in your question, I found {len(matches)} relevant title(s). Here are the closest matches from our catalog." if matches else "I couldn't find a close match in the current catalog. Try asking for a topic, author, genre, or a skill such as Python, AI, algorithms or science.")
    return jsonify(answer=answer, recommendations=[{"id":b.id,"title":b.title,"author":b.author,"genre":b.genre,"description":b.description,"available_copies":b.available_copies,"year":b.year,"cover_url":b.cover_url} for b in matches[:5]])


@app.get("/api/health")
def health():
    return jsonify(status="ok", app="LibriQ", demo_data=True)


with app.app_context():
    db.create_all()
    # Additive SQLite migration for databases created by the previous LibriQ version.
    columns = {column["name"] for column in inspect(db.engine).get_columns("book")}
    if "cover_url" not in columns:
        with db.engine.begin() as connection:
            connection.execute(text("ALTER TABLE book ADD COLUMN cover_url VARCHAR(500) DEFAULT ''"))
    seed_database()



def _rule_override_path():
    path = BASE_DIR / "data" / "rule_overrides.json"
    path.parent.mkdir(exist_ok=True)
    return path

def _enabled_rule_ids(rule_count):
    import json
    path = _rule_override_path()
    if not path.exists():
        return list(range(rule_count))
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        return [i for i in range(rule_count) if saved.get(str(i), True)]
    except (ValueError, OSError):
        return list(range(rule_count))

@app.get("/api/rules")
def get_neuro_symbolic_rules():
    from ml.neuro_symbolic import RULES, describe_rules
    enabled = set(_enabled_rule_ids(len(RULES)))
    rules = describe_rules()
    for i, rule in enumerate(rules):
        rule["id"] = i
        rule["enabled"] = i in enabled
    return jsonify(count=len(RULES), enabled_count=len(enabled), rules=rules)


@app.post("/api/rules/toggle")
def toggle_neuro_symbolic_rule():
    import json
    from ml.neuro_symbolic import RULES
    data = request.get_json(silent=True) or {}
    try:
        rule_id = int(data.get("id"))
    except (TypeError, ValueError):
        return jsonify(error="A valid rule id is required."), 400
    if rule_id < 0 or rule_id >= len(RULES):
        return jsonify(error="Unknown rule id."), 404
    if not isinstance(data.get("enabled"), bool):
        return jsonify(error="Enabled must be true or false."), 400
    path = _rule_override_path()
    current = {str(i): True for i in range(len(RULES))}
    if path.exists():
        try: current.update(json.loads(path.read_text(encoding="utf-8")))
        except (ValueError, OSError): pass
    current[str(rule_id)] = data["enabled"]
    path.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return jsonify(id=rule_id, enabled=data["enabled"], enabled_count=len(_enabled_rule_ids(len(RULES))))


@app.post("/api/model/evaluation")
def evaluate_neuro_model():
    from ml.neuro_symbolic import evaluate_catalog_model
    books = Book.query.order_by(Book.id).all()
    return jsonify(evaluate_catalog_model(books))


@app.post("/api/what-if")
def compare_reasoning_scenarios():
    from ml.neuro_symbolic import run_neuro_symbolic
    data = request.get_json(silent=True) or {}
    first = str(data.get("first", "")).strip()
    second = str(data.get("second", "")).strip()
    if not first or not second:
        return jsonify(error="Enter both scenario descriptions."), 400
    books = Book.query.order_by(Book.id).all()
    from ml.neuro_symbolic import RULES
    enabled = _enabled_rule_ids(len(RULES))
    a = run_neuro_symbolic(books, first, "forward", enabled)
    b = run_neuro_symbolic(books, second, "forward", enabled)
    ids_a = {str(x["id"]): x for x in a["results"]}
    ids_b = {str(x["id"]): x for x in b["results"]}
    shared = sorted(set(ids_a) & set(ids_b)); only_a = sorted(set(ids_a)-set(ids_b)); only_b = sorted(set(ids_b)-set(ids_a))
    return jsonify(first={"query":first,"mode":"forward","results":a["results"]}, second={"query":second,"mode":"forward","results":b["results"]},
                   shared=[ids_a[x]["title"] for x in shared], only_first=[ids_a[x]["title"] for x in only_a],
                   only_second=[ids_b[x]["title"] for x in only_b])


@app.post("/api/learning-path")
def build_learning_path():
    data = request.get_json(silent=True) or {}
    goal = str(data.get("goal", "")).strip().lower()
    if not goal:
        return jsonify(error="Choose a learning goal."), 400
    books = Book.query.order_by(Book.title).all()
    # Transparent prerequisite map; only include titles actually present in the catalogue.
    prerequisite_map = {
      "artificial intelligence": ["Python Programming", "Machine Learning", "Deep Learning", "Artificial Intelligence: A Modern Approach"],
      "programming": ["Python Programming", "Algorithms Unlocked", "Clean Code", "The Pragmatic Programmer"],
      "data science": ["Python Programming", "Data Science Handbook", "Designing Data-Intensive Applications"],
      "science": ["A Brief History of Time", "Cosmos", "The Code Book"]
    }
    titles = prerequisite_map.get(goal, [b.title for b in books if goal in (b.genre+" "+b.title).lower()][:5])
    by_title = {b.title.lower(): b for b in books}
    path=[]
    for i,title in enumerate(titles):
        b=by_title.get(title.lower())
        if b:
            reason = "Foundation: build prerequisite knowledge." if i == 0 else "Next step: builds on earlier topics in this suggested sequence."
            path.append({"title":b.title,"author":b.author,"genre":b.genre,"reason":reason})
    return jsonify(goal=goal,path=path,message="No matching catalogue titles were found for this learning goal." if not path else "Suggested sequence assembled from the current LibriQ catalogue and a transparent prerequisite map.")



# --- Additive SWI-Prolog Expert System integration (kept separate from existing features) ---
PROLOG_DIR = BASE_DIR / "prolog"
PROLOG_MAIN = PROLOG_DIR / "main.pl"

def _find_swipl():
    """Find SWI-Prolog on PATH or in common Windows installation folders."""
    on_path = shutil.which("swipl")
    if on_path:
        return on_path
    candidates = [
        Path(r"C:\Program Files\swipl\bin\swipl.exe"),
        Path(r"C:\Program Files (x86)\swipl\bin\swipl.exe"),
    ]
    return str(next((candidate for candidate in candidates if candidate.is_file()), "")) or None


def _run_prolog(goal, timeout=12):
    """Run a predefined, server-controlled Prolog goal; never pass raw user code."""
    executable = _find_swipl()
    if not executable:
        return {"available": False, "error": "SWI-Prolog was not found. Install it or add its bin folder to PATH."}
    try:
        result = subprocess.run(
            [executable, "-q", "-s", str(PROLOG_MAIN), "-g", goal, "-t", "halt"],
            cwd=str(BASE_DIR), capture_output=True, text=True, timeout=timeout
        )
        if result.returncode != 0:
            return {"available": True, "error": (result.stderr or result.stdout).strip() or "Prolog query failed."}
        return {"available": True, "output": result.stdout.strip(), "stderr": result.stderr.strip()}
    except subprocess.TimeoutExpired:
        return {"available": True, "error": "The Prolog query exceeded the time limit."}

@app.get("/expert-system")
def expert_system_page():
    return render_template("expert_system.html")

@app.get("/api/expert/status")
def expert_system_status():
    facts_text = (PROLOG_DIR / "facts.pl").read_text(encoding="utf-8")
    rules_text = (PROLOG_DIR / "rules.pl").read_text(encoding="utf-8")
    fact_count = sum(1 for line in facts_text.splitlines() if line.strip() and not line.lstrip().startswith("%") and line.rstrip().endswith("."))
    rule_count = sum(1 for line in rules_text.splitlines() if ":-" in line and not line.lstrip().startswith("%"))
    executable = _find_swipl()
    return jsonify(online=bool(executable), executable=executable,
                   facts=fact_count, rules=rule_count, modules=11,
                   message="SWI-Prolog is ready." if executable else "Install SWI-Prolog or add its bin folder to PATH to enable live reasoning.")

@app.get("/api/expert/facts")
def expert_system_facts():
    facts = []
    for line in (PROLOG_DIR / "facts.pl").read_text(encoding="utf-8").splitlines():
        clean = line.strip()
        if clean and not clean.startswith("%") and clean.endswith("."):
            facts.append(clean)
    return jsonify(facts=facts, count=len(facts), vocabulary=[
        {"predicate":"book/1", "meaning":"A catalogue book identifier."},
        {"predicate":"author/2", "meaning":"Connects a book with its author."},
        {"predicate":"genre/2", "meaning":"Connects a book with its genre."},
        {"predicate":"student/1", "meaning":"A library member identifier."},
        {"predicate":"likes/2", "meaning":"A student's reading interest."},
        {"predicate":"available/1", "meaning":"A book currently available to borrow."},
        {"predicate":"subclass/2", "meaning":"A class hierarchy relationship."},
        {"predicate":"property/2", "meaning":"A property attached to a class and inherited by subclasses."},
        {"predicate":"related/2", "meaning":"A semantic relationship between knowledge topics."},
        {"predicate":"prerequisite/2", "meaning":"A book or learning topic that should precede another."},
        {"predicate":"borrowed/2", "meaning":"A student-book borrowing relationship."},
        {"predicate":"membership/2", "meaning":"A student's library membership category."},
        {"predicate":"reference_only/1", "meaning":"A book excluded from ordinary borrowing."},
        {"predicate":"suspended/1", "meaning":"A student whose borrowing privileges are suspended."},
        {"predicate":"has_reached_limit/1", "meaning":"A student who has reached the borrowing limit."},
        {"predicate":"has_unpaid_fine/1", "meaning":"A student with an unpaid library fine."}
    ])

@app.post("/api/expert/ask")
def expert_system_ask():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    if not question:
        return jsonify(error="Enter a question first."), 400
    if len(question) > 300:
        return jsonify(error="Please keep the question under 300 characters."), 400
    q = question.lower()
    if any(word in q for word in ("eligible", "borrow", "borrowing")):
        goal = "(can_borrow(student1)->writeln('Student1 is eligible to borrow.');writeln('Student1 is not eligible to borrow.'))"
        explanation = "Evaluated the eligibility rule using membership, suspension, borrowing-limit and fine conditions."
    elif any(word in q for word in ("available", "in stock")):
        goal = "available_books(Books),write_canonical(Books),nl"
        explanation = "Collected all currently available book identifiers using findall/3 and sort/2."
    elif any(word in q for word in ("why", "explain", "reason")):
        goal = "(how_recommended(student1,python_programming,Why)->write(Why),nl;writeln('No proof found for this recommendation.'))"
        explanation = "The explanation predicate reports the rule path that supports the recommendation."
    else:
        goal = "findall(Book,recommend(student1,Book),Raw),sort(Raw,Books),write_canonical(Books),nl"
        explanation = "Applied direct-interest and related-interest recommendation rules, requiring availability."
    result = _run_prolog(goal)
    if not result.get("available") or result.get("error"):
        return jsonify(question=question, **result), 503 if not result.get("available") else 500
    return jsonify(question=question, answer=result.get("output", ""), explanation=explanation, engine="SWI-Prolog")

@app.post("/api/expert/manage")
def expert_system_manage():
    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "")).strip().lower()
    book = str(data.get("book", "")).strip().lower()
    if action in {"add", "remove"} and not re.fullmatch(r"[a-z][a-z0-9_]{1,59}", book):
        return jsonify(error="Enter a valid book identifier using letters, numbers and underscores."), 400
    if action == "add":
        goal = f"add_available({book}),save_dynamic_knowledge('data/library_facts.pl'),writeln('Availability fact asserted and saved.')"
    elif action == "remove":
        goal = f"remove_available({book}),save_dynamic_knowledge('data/library_facts.pl'),writeln('Availability fact retracted and saved.')"
    elif action == "save":
        goal = "save_dynamic_knowledge('data/library_facts.pl'),writeln('Dynamic knowledge saved.')"
    elif action == "load":
        goal = "load_external_knowledge('data/library_facts.pl'),writeln('Saved knowledge loaded.')"
    else:
        return jsonify(error="Choose add, remove, save or load."), 400
    result = _run_prolog(goal)
    if not result.get("available") or result.get("error"):
        return jsonify(**result), 503 if not result.get("available") else 500
    return jsonify(message=result.get("output", "Operation completed."), action=action)

@app.get("/api/expert/tests")
def expert_system_tests():
    result = _run_prolog("run_tests_report")
    if not result.get("available") or result.get("error"):
        return jsonify(**result), 503 if not result.get("available") else 500
    output = result.get("output", "") + "\n" + result.get("stderr", "")
    return jsonify(output=output.strip(), engine="SWI-Prolog", executed=True)

if __name__ == "__main__":
    app.run(debug=True, port=5000)

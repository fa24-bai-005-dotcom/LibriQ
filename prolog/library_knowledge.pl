% LibriQ demonstration knowledge base.
% Facts are examples for the KRR / Prolog module.
book(python_programming).
book(machine_learning).
book(deep_learning).
book(data_science_handbook).
genre(python_programming, programming).
genre(machine_learning, artificial_intelligence).
genre(deep_learning, artificial_intelligence).
genre(data_science_handbook, data_science).
likes(student1, programming).
likes(student1, artificial_intelligence).
related(programming, artificial_intelligence).
related(artificial_intelligence, data_science).
available(python_programming).
available(machine_learning).
available(data_science_handbook).
prerequisite(python_programming, machine_learning).
prerequisite(machine_learning, deep_learning).

recommend(Student, Book) :-
    likes(Student, Interest),
    genre(Book, Interest),
    available(Book).

recommend(Student, Book) :-
    likes(Student, Interest),
    related(Interest, RelatedInterest),
    genre(Book, RelatedInterest),
    available(Book).

eligible_to_borrow(Student) :-
    \+ has_reached_limit(Student),
    \+ has_unpaid_fine(Student).

reading_next(CompletedBook, NextBook) :-
    prerequisite(CompletedBook, NextBook).

explain_recommendation(Student, Book, direct_interest_match) :-
    likes(Student, Interest),
    genre(Book, Interest),
    available(Book).

explain_recommendation(Student, Book, related_interest_match) :-
    likes(Student, Interest),
    related(Interest, RelatedInterest),
    genre(Book, RelatedInterest),
    available(Book).

% Example queries:
% ?- recommend(student1, Book).
% ?- reading_next(python_programming, Next).
% ?- explain_recommendation(student1, machine_learning, Why).


% Expanded subject and reading facts for the LibriQ 2.0 demonstration.
genre(clean_code, programming).
genre(algorithms_unlocked, programming).
genre(eloquent_javascript, programming).
genre(hands_on_machine_learning, artificial_intelligence).
genre(pattern_recognition, artificial_intelligence).
genre(cosmos, science).
genre(the_hobbit, fiction).
genre(the_alchemist, fiction).
genre(atomic_habits, personal_development).
genre(sapiens, history).

% Additional sample user interests.
likes(student1, science).
likes(student1, fiction).

% More reusable reasoning rules.
books_in_genre(Genre, Book) :- genre(Book, Genre).
borrowable(Book) :- available(Book).
next_reading(Book, Next) :- prerequisite(Book, Next).

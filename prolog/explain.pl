% Explanation predicates expose the proof basis in human-readable form.
how_recommended(Student, Book, Explanation) :-
    explain_recommendation(Student, Book, Reason),
    ( Reason = direct_interest_match
    -> Explanation = 'Direct match: the student interest matches the book genre and the book is available.'
    ;  Explanation = 'Related match: a topic relationship connects the student interest to the available book genre.'
    ).

% Assignment-style how/2 interface: ask how a supported conclusion was reached.
how(recommend(Student, Book), Explanation) :-
    how_recommended(Student, Book, Explanation).
how(can_borrow(Student), Explanation) :-
    ( can_borrow(Student)
    -> Explanation = 'The student exists, is not suspended, has not reached the borrowing limit, and has no unpaid fine.'
    ;  Explanation = 'At least one borrowing condition could not be proven under the closed-world assumption.'
    ).

why_not_recommended(Student, Book, 'The book is not currently available.') :-
    genre(Book, _), \+ available(Book), student(Student), !.
why_not_recommended(Student, Book, 'No matching direct or related interest rule could be proven.') :-
    student(Student), book(Book).

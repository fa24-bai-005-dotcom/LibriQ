% Horn-clause rules (15+), with multi-level dependencies, variables and recursion.
books_in_genre(G, B) :- genre(B, G).
likes_book(S, B) :- likes(S, G), genre(B, G).
related_interest(G, R) :- related(G, R).
related_interest(G, R) :- related(R, G).
recommend(S, B) :- likes_book(S, B), available(B).
recommend(S, B) :- likes(S, G), related_interest(G, R), genre(B, R), available(B).
suitable_book(S, B) :- recommend(S, B), \+ borrowed(S, B).
can_borrow(S) :- student(S), \+ has_reached_limit(S), \+ has_unpaid_fine(S), \+ suspended(S).
can_borrow_book(S, B) :- can_borrow(S), available(B), \+ reference_only(B).
reading_next(B, N) :- prerequisite(B, N).
prerequisite_chain(A, B) :- prerequisite(A, B).
prerequisite_chain(A, C) :- prerequisite(A, B), prerequisite_chain(B, C).
connected_topic(A, B) :- related(A, B).
connected_topic(A, C) :- related(A, B), connected_topic(B, C).
student_recommendation(S, B) :- student(S), suitable_book(S, B), can_borrow(S).
explain_recommendation(S, B, direct_interest_match) :- likes(S, G), genre(B, G), available(B).
explain_recommendation(S, B, related_interest_match) :- likes(S, G), related_interest(G, R), genre(B, R), available(B).

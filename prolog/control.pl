% Cut commits to the first matching membership category.
loan_limit(Student, 5) :- membership(Student, premium), !.
loan_limit(Student, 3) :- membership(Student, regular), !.
loan_limit(_, 0).
% Goal order is intentional: verify student before checking policy exceptions.
controlled_eligibility(Student) :- student(Student), \+ suspended(Student), \+ has_reached_limit(Student), \+ has_unpaid_fine(Student).

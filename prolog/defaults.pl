% Defaults are defeasible: exceptions override the default conclusion.
default_borrowable(Book) :- book(Book), \+ reference_only(Book).
default_student_active(Student) :- student(Student), \+ suspended(Student).
% Meaningful negation-as-failure examples under the documented closed-world assumption.
not_currently_available(Book) :- book(Book), \+ available(Book).
student_has_no_fine(Student) :- student(Student), \+ has_unpaid_fine(Student).
student_not_suspended(Student) :- student(Student), \+ suspended(Student).

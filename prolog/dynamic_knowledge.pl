% Dynamic facts used by the librarian-managed knowledge base.
:- dynamic available/1.
:- dynamic student/1.
:- dynamic likes/2.

add_available(Book) :-
    atom(Book),
    ( available(Book) -> true ; assertz(available(Book)) ).

remove_available(Book) :-
    ( retract(available(Book)) -> true ; true ).

add_student(Student) :-
    atom(Student),
    ( student(Student) -> true ; assertz(student(Student)) ).

add_interest(Student, Interest) :-
    atom(Student),
    atom(Interest),
    ( likes(Student, Interest) -> true ; assertz(likes(Student, Interest)) ).

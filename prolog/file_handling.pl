% Persist librarian-managed dynamic knowledge.
% Saved files are read as data; only supported ground facts are accepted.

save_dynamic_knowledge(File) :-
    atom(File),
    setup_call_cleanup(
        open(File, write, Stream),
        (
            writeln(Stream, '% LibriQ saved dynamic knowledge.'),
            forall(
                available(Book),
                write_term(Stream, available(Book), [fullstop(true), nl(true)])
            ),
            forall(
                likes(Student, Interest),
                write_term(Stream, likes(Student, Interest), [fullstop(true), nl(true)])
            ),
            forall(
                student(Student),
                write_term(Stream, student(Student), [fullstop(true), nl(true)])
            )
        ),
        close(Stream)
    ).

load_external_knowledge(File) :-
    atom(File),
    exists_file(File),
    setup_call_cleanup(
        open(File, read, Stream),
        load_saved_terms(Stream),
        close(Stream)
    ).

load_saved_terms(Stream) :-
    read_term(Stream, Term, []),
    (   Term == end_of_file
    ->  true
    ;   load_saved_term(Term),
        load_saved_terms(Stream)
    ).

% Accept only recognized, ground dynamic facts. Ignore everything else.
load_saved_term(available(Book)) :-
    atom(Book),
    !,
    add_available(Book).
load_saved_term(student(Student)) :-
    atom(Student),
    !,
    add_student(Student).
load_saved_term(likes(Student, Interest)) :-
    atom(Student),
    atom(Interest),
    !,
    add_interest(Student, Interest).
load_saved_term(_).

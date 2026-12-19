% LibriQ menu-driven SWI-Prolog interface.
% Start from the project root with: swipl -q -s prolog/main.pl -g start

start :-
    repeat,
    nl, writeln('======================================'),
    writeln('       LIBRIQ PROLOG EXPERT SYSTEM'),
    writeln('======================================'),
    writeln('1. View available books'),
    writeln('2. Recommend books for student1'),
    writeln('3. Check student borrowing eligibility'),
    writeln('4. Explain a recommendation'),
    writeln('5. View prerequisite chain'),
    writeln('6. Run system tests'),
    writeln('7. Save dynamic knowledge'),
    writeln('8. Load saved knowledge'),
    writeln('9. Add an available book fact'),
    writeln('10. Demonstrate collection predicates'),
    writeln('0. Exit'),
    write('Select an option (include a period): '), flush_output,
    read(Choice),
    ( integer(Choice), between(0, 10, Choice)
    -> menu_action(Choice)
    ;  writeln('Invalid option. Enter a number from 0 to 10 followed by a period.')
    ),
    Choice == 0, !.

menu_action(0) :- writeln('Goodbye from LibriQ Expert System.').
menu_action(1) :- available_books(Books), writeln(Books).
menu_action(2) :- findall(B, recommend(student1, B), Raw), sort(Raw, Books), writeln(Books).
menu_action(3) :- (can_borrow(student1) -> writeln('Student1 is eligible.') ; writeln('Student1 is not eligible.')).
menu_action(4) :- (how_recommended(student1, python_programming, Why) -> writeln(Why) ; writeln('No explanation available.')).
menu_action(5) :- findall(B, prerequisite_chain(python_programming, B), Raw), sort(Raw, Books), writeln(Books).
menu_action(6) :- run_tests_report.
menu_action(7) :-
    libriq_data_file('library_facts.pl', SavedFile),
    ( save_dynamic_knowledge(SavedFile)
    -> writeln('Knowledge saved.')
    ;  writeln('Could not save knowledge.')
    ).
menu_action(8) :-
    libriq_data_file('library_facts.pl', SavedFile),
    ( load_external_knowledge(SavedFile)
    -> writeln('Knowledge loaded without duplicate facts.')
    ;  writeln('Could not load knowledge.')
    ).
menu_action(9) :-
    write('Enter a book identifier (lowercase atom, followed by a period): '), flush_output,
    read(Book),
    ( atom(Book), add_available(Book)
    -> writeln('Availability fact added.')
    ;  writeln('Invalid book identifier.')
    ).
menu_action(10) :-
    available_books(Available),
    unique_authors(Authors),
    format('findall/3 available books: ~w~n', [Available]),
    format('setof/3 unique authors: ~w~n', [Authors]),
    (books_by_genre(programming, Programming) -> format('bagof/3 programming books: ~w~n', [Programming]) ; true).

:- begin_tests(libriq).

test(book_fact) :- book(python_programming).
test(genre_fact) :- genre(clean_code, programming).
test(direct_recommendation) :- recommend(student1, python_programming).
test(related_recommendation) :- recommend(student1, data_science_handbook).
test(student_eligible) :- can_borrow(student1).
test(suspended_not_eligible, [fail]) :- can_borrow(student3).
test(prerequisite) :- reading_next(python_programming, machine_learning).
test(recursive_prerequisite) :- prerequisite_chain(python_programming, deep_learning).
test(inherited_property) :- inherited_property(programming_book, can_be_catalogued).
test(default_borrowable) :- default_borrowable(clean_code).
test(default_exception, [fail]) :- default_borrowable(encyclopedia_set).
test(naf_unavailable, [fail]) :- not_currently_available(clean_code).
test(cut_premium_limit) :- loan_limit(student2, 5).
test(collection_findall) :- available_books(Books), member(cosmos, Books).
test(collection_setof) :- unique_authors(Authors), member(carl_sagan, Authors).
test(collection_bagof) :- books_by_genre(programming, Books), member(clean_code, Books).
test(naf_suspended) :- student_not_suspended(student1).
test(default_active_student) :- default_student_active(student1).
test(dynamic_add_remove, [setup(add_available(test_book)), cleanup(remove_available(test_book))]) :- available(test_book).
test(explanation_facility) :- how(recommend(student1, python_programming), Explanation), atom(Explanation).
test(rule_dependency_three_levels) :- student_recommendation(student1, python_programming).
test(related_topic_recursion) :- connected_topic(programming, data_science).

:- end_tests(libriq).

% Explicit expected-versus-actual report for the assignment submission.
assignment_case(book_fact, book(python_programming), true).
assignment_case(genre_fact, genre(clean_code, programming), true).
assignment_case(direct_recommendation, recommend(student1, python_programming), true).
assignment_case(related_recommendation, recommend(student1, data_science_handbook), true).
assignment_case(student_eligible, can_borrow(student1), true).
assignment_case(suspended_student_rejected, can_borrow(student3), false).
assignment_case(prerequisite_fact, reading_next(python_programming, machine_learning), true).
assignment_case(recursive_chain, prerequisite_chain(python_programming, deep_learning), true).
assignment_case(inherited_property, inherited_property(programming_book, can_be_catalogued), true).
assignment_case(default_borrowable, default_borrowable(clean_code), true).
assignment_case(default_exception, default_borrowable(encyclopedia_set), false).
assignment_case(naf_unavailable, not_currently_available(clean_code), false).
assignment_case(premium_cut_limit, loan_limit(student2, 5), true).
assignment_case(findall_collection, (available_books(B), member(cosmos, B)), true).
assignment_case(setof_collection, (unique_authors(A), member(carl_sagan, A)), true).
assignment_case(bagof_collection, (books_by_genre(programming, B), member(clean_code, B)), true).
assignment_case(naf_suspension, student_not_suspended(student1), true).
assignment_case(default_active, default_student_active(student1), true).
assignment_case(explanation_how, (how(recommend(student1, python_programming), E), atom(E)), true).
assignment_case(three_level_rule_chain, student_recommendation(student1, python_programming), true).
assignment_case(recursive_topic_chain, connected_topic(programming, data_science), true).

actual_result(Goal, Result) :-
    ( catch(call(Goal), _, fail) -> Result = true ; Result = false ).

print_assignment_case(Name, Goal, Expected, Passed) :-
    actual_result(Goal, Actual),
    (Actual == Expected -> Passed = true ; Passed = false),
    format('~w | expected: ~w | actual: ~w | ~w~n',
           [Name, Expected, Actual, Passed]).

run_tests_report :-
    writeln('--- LibriQ AIC372 expected vs actual test report ---'),
    findall(Name-Goal-Expected, assignment_case(Name, Goal, Expected), Cases),
    maplist(report_case, Cases, Results),
    include(==(false), Results, Failures),
    length(Cases, Total), length(Failures, Failed), Passed is Total - Failed,
    format('SUMMARY | total: ~w | passed: ~w | failed: ~w~n', [Total, Passed, Failed]),
    run_tests([libriq]).

report_case(Name-Goal-Expected, Passed) :-
    print_assignment_case(Name, Goal, Expected, Passed).

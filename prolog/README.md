# LibriQ SWI-Prolog Expert System

## Run
From the LibriQ project root:

```bash
swipl -q -s prolog/main.pl -g start
```

At the Prolog prompt, the equivalent interactive command is `?- start.` after consulting `prolog/main.pl`.

## Module map
- `facts.pl`: domain facts, predicate vocabulary and taxonomy.
- `rules.pl`: Horn-clause rules, recommendation and recursive relationships.
- `inheritance.pl`: class ancestry and inherited properties.
- `defaults.pl`: default conclusions, exceptions and negation-as-failure.
- `control.pl`: cut and procedural goal ordering.
- `dynamic_knowledge.pl`: dynamic predicates, `assertz/1` and `retractall/1`.
- `collections.pl`: `findall/3`, `bagof/3`, `setof/3`.
- `explain.pl`: explanation predicates.
- `file_handling.pl`: trusted external Prolog file loading and saving.
- `interface.pl`: menu-driven console.
- `tests.pl`: automated unit tests.

## Web integration
The homepage includes an additive Expert System section linked from the main navigation; `/expert-system` remains available as a standalone view. It invokes a local `swipl` executable for server-controlled query patterns. Install SWI-Prolog and ensure `swipl` is on PATH. The existing Flask/Python recommender remains independent.

## Important modelling note
The facts are academic demonstration data, not live student records. The closed-world assumption means a fact not present in this knowledge base is treated as unproven; it does not establish real-world truth. Expand the source notes and verify each reference before final submission.

## Assignment demonstrations (AIC372)

Open the SWI-Prolog prompt from the project root and load the complete system:

```prolog
?- consult('prolog/main.pl').
?- start.
```

Useful demonstration queries:

```prolog
?- recommend(student1, Book).
?- student_recommendation(student1, Book).
?- trace, recommend(student1, Book), notrace.
?- prerequisite_chain(python_programming, Book).
?- inherited_property(programming_book, Property).
?- default_borrowable(encyclopedia_set).
?- default_borrowable(clean_code).
?- not_currently_available(encyclopedia_set).
?- loan_limit(student2, Limit).
?- add_available(new_title).
?- remove_available(new_title).
?- available_books(Books).
?- books_by_genre(programming, Books).
?- unique_authors(Authors).
?- how(recommend(student1, python_programming), Explanation).
?- run_tests_report.
```

`trace/0` displays SWI-Prolog's SLD goal-resolution trace in the console. The test report prints expected and actual truth values for 22 assignment cases and then runs the PL-Unit suite. Record the output from the actual machine used for the final report; do not treat planned output as an executed result.

## Closed-world and default reasoning

The knowledge base uses the closed-world assumption for the explicitly documented NAF predicates: if the system cannot prove `available(Book)`, it may conclude `not_currently_available(Book)` for a known catalogue book. This is a limitation of the demonstration knowledge base, not proof about the real-world library. Default predicates are defeasible: adding `reference_only(Title)` defeats `default_borrowable(Title)`; adding `suspended(Student)` defeats `default_student_active(Student)`.

## Predicate vocabulary

| Predicate | Meaning |
|---|---|
| `book/1` | A catalogue title identifier. |
| `author/2` | Connects a title to its author. |
| `genre/2` | Connects a title to its genre. |
| `student/1` | A library member identifier. |
| `likes/2` | Connects a student to a reading interest. |
| `available/1` | A title currently available in the demo knowledge base. |
| `borrowed/2` | A student-title borrowing relationship. |
| `membership/2` | A student's membership category. |
| `reference_only/1` | A title excluded from ordinary borrowing. |
| `suspended/1` | A student with suspended privileges. |
| `has_reached_limit/1` | A student who has reached the borrowing limit. |
| `has_unpaid_fine/1` | A student with an unpaid fine. |
| `related/2` | A semantic relationship between topics. |
| `prerequisite/2` | A prerequisite reading relationship. |
| `subclass/2` | A child-parent class relationship. |
| `property/2` | A property attached to a class for inheritance. |

## Sources and data provenance

- SWI-Prolog Reference Manual: https://www.swi-prolog.org/pldoc/doc_for?object=manual
- SWI-Prolog documentation for built-in predicates: https://www.swi-prolog.org/pldoc/man?section=predsummary
- Open Library catalogue: https://openlibrary.org/ (bibliographic cross-checking for title and author metadata)
- WorldCat catalogue: https://search.worldcat.org/ (independent bibliographic cross-checking)

The current fact set is a teaching/demo knowledge base. Before submission, cross-check the book-author and classification records against catalogue or publisher entries and record the specific records consulted. The topic relationships, membership examples, policy exceptions and student identifiers are explicitly illustrative domain assumptions created for this assignment, not sourced real-person records.

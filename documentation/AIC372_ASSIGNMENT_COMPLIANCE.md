# LibriQ — AIC372 Knowledge Representation & Reasoning
## Implementation and evidence checklist

This document maps the SWI-Prolog implementation to the assignment. It is a report scaffold; fill in team members, screenshots, exact machine details, and observed execution results after running the project locally.

### System overview
LibriQ is a library-management application with an additive SWI-Prolog expert-system component. The existing Flask application and its existing catalogue, dashboard, recommendation and animation sections remain separate. The Prolog component provides a symbolic knowledge base, Horn-clause inference, inheritance, defaults, closed-world reasoning, dynamic knowledge updates, explanations, a menu interface and automated tests.

### File/module design
- `prolog/facts.pl`: domain facts, dynamic declarations, taxonomy and relationships.
- `prolog/rules.pl`: recommendation, eligibility, recursive prerequisite and topic rules.
- `prolog/inheritance.pl`: recursive ancestor and inherited-property rules.
- `prolog/defaults.pl`: default conclusions and negation-as-failure predicates.
- `prolog/control.pl`: cut and controlled goal ordering.
- `prolog/dynamic_knowledge.pl`: runtime assertion and retraction.
- `prolog/collections.pl`: `findall/3`, `bagof/3`, `setof/3` demonstrations.
- `prolog/explain.pl`: `how/2`, recommendation explanation and why-not predicates.
- `prolog/file_handling.pl`: trusted external fact loading and persistence.
- `prolog/interface.pl`: menu-driven terminal interface.
- `prolog/tests.pl`: PL-Unit tests and expected-versus-actual report.
- `prolog/main.pl`: single entry point loading the modules.

### Knowledge engineering
The knowledge base includes more than 40 fact clauses covering books, authors, genres, students, interests, availability, borrowing, membership, policy exceptions, topic relationships, prerequisites, class relationships and class properties. The predicate vocabulary is documented in `prolog/README.md`. Book-author metadata should be checked against Open Library or WorldCat records before final submission. Policy/student examples are illustrative assumptions.

### Inference demonstrations
Run the following in SWI-Prolog after consulting `prolog/main.pl`:

```prolog
?- recommend(student1, Book).
?- student_recommendation(student1, Book).
?- trace, recommend(student1, Book), notrace.
?- prerequisite_chain(python_programming, Book).
```

The `trace/0` command exposes SWI-Prolog's SLD resolution/backtracking trace. Variables in these queries demonstrate unification; recursive clauses are provided by `prerequisite_chain/2`, `connected_topic/2`, and `ancestor_class/2`.

### Inheritance and defaults
The hierarchy is represented by `subclass/2` and `property/2`. Query inherited properties with `inherited_property(programming_book, Property)`. Default exceptions can be demonstrated by comparing `default_borrowable(clean_code)` with `default_borrowable(encyclopedia_set)`, and by asserting a `suspended/1` fact before querying `default_student_active/1`.

### Dynamic knowledge and collections
Demonstrate `add_available/1`, `remove_available/1`, `save_dynamic_knowledge/1`, and `load_external_knowledge/1`. Demonstrate `available_books/1`, `books_by_genre/2`, and `unique_authors/1` for the three collection predicates.

### Explanation and interface
Use `how(recommend(student1, python_programming), Explanation)` and `why_not_recommended/3`. Launch the interactive terminal menu with `?- start.`. The website page `/expert-system` provides the dedicated user interface, query presets, fact explorer, rule descriptions, explanation display, advanced KRR notes and a test runner.

### Test evidence — MUST BE COMPLETED ON THE SUBMISSION MACHINE
Run:

```prolog
?- run_tests_report.
```

Attach the actual console output and screenshots. The report emits 22 named expected-versus-actual checks and then runs the PL-Unit suite. Do not fill in actual results by assumption; copy the output from a successful run. If any case fails, fix it and rerun the full suite.

### Team contributions
| Team member | Individual contribution | Evidence |
|---|---|---|
| Member 1 — fill in | Knowledge engineering and fact sourcing | Add commits/screenshots |
| Member 2 — fill in | Rule engine and reasoning features | Add commits/query traces |
| Member 3 — fill in | UI integration, testing and documentation | Add commits/test evidence |

### References
- SWI-Prolog Reference Manual: https://www.swi-prolog.org/pldoc/doc_for?object=manual
- SWI-Prolog built-in predicate summary: https://www.swi-prolog.org/pldoc/man?section=predsummary
- Open Library: https://openlibrary.org/
- WorldCat: https://search.worldcat.org/

:- dynamic available/1, student/1, likes/2, borrowed/2.
% LibriQ AIC372 knowledge base. Demonstration facts; extend with verified catalogue data.
% Core book facts
book(python_programming). book(machine_learning). book(deep_learning).
book(data_science_handbook). book(clean_code). book(algorithms_unlocked).
book(eloquent_javascript). book(hands_on_machine_learning). book(pattern_recognition).
book(cosmos). book(the_hobbit). book(the_alchemist). book(atomic_habits).
book(sapiens). book(computer_networking). book(database_systems).
book(artificial_intelligence_modern_approach). book(a_brief_history_of_time).
book(pragmatic_programmer). book(introduction_to_algorithms). book(encyclopedia_set).

% Authors
author(python_programming, mark_lutz). author(machine_learning, andrew_ng).
author(deep_learning, ian_goodfellow). author(data_science_handbook, jake_vanderplas).
author(clean_code, robert_martin). author(algorithms_unlocked, thomas_cormen).
author(eloquent_javascript, marijn_haverbeke). author(hands_on_machine_learning, aurelien_geron).
author(pattern_recognition, christopher_bishop). author(cosmos, carl_sagan).
author(the_hobbit, jrr_tolkien). author(the_alchemist, paulo_coelho).
author(atomic_habits, james_clear). author(sapiens, yuval_noah_harari).
author(computer_networking, james_kurose). author(database_systems, abraham_silberschatz).
author(artificial_intelligence_modern_approach, russell_norvig).
author(a_brief_history_of_time, stephen_hawking).
author(pragmatic_programmer, andrew_hunt). author(introduction_to_algorithms, thomas_cormen).

% Genres
genre(python_programming, programming). genre(machine_learning, artificial_intelligence).
genre(deep_learning, artificial_intelligence). genre(data_science_handbook, data_science).
genre(clean_code, programming). genre(algorithms_unlocked, programming).
genre(eloquent_javascript, programming). genre(hands_on_machine_learning, artificial_intelligence).
genre(pattern_recognition, artificial_intelligence). genre(cosmos, science).
genre(the_hobbit, fantasy). genre(the_alchemist, fiction).
genre(atomic_habits, personal_development). genre(sapiens, history).
genre(computer_networking, computer_science). genre(database_systems, computer_science).
genre(artificial_intelligence_modern_approach, artificial_intelligence).
genre(a_brief_history_of_time, science). genre(pragmatic_programmer, programming).
genre(introduction_to_algorithms, programming).

% Learners and interests
student(student1). student(student2). student(student3).
likes(student1, programming). likes(student1, artificial_intelligence).
likes(student1, science). likes(student2, personal_development).
likes(student2, fiction). likes(student3, fantasy).
likes(student3, history).

% Stock, circulation and policy facts
available(python_programming). available(machine_learning). available(data_science_handbook).
available(clean_code). available(algorithms_unlocked). available(eloquent_javascript).
available(hands_on_machine_learning). available(pattern_recognition). available(cosmos).
available(the_hobbit). available(the_alchemist). available(atomic_habits).
available(sapiens). available(computer_networking). available(database_systems).
available(artificial_intelligence_modern_approach). available(a_brief_history_of_time).
available(pragmatic_programmer). available(introduction_to_algorithms).
reference_only(encyclopedia_set). suspended(student3).
has_reached_limit(student3). has_unpaid_fine(student3).
membership(student1, regular). membership(student2, premium).
membership(student3, regular).

% Topic relationships and prerequisite links
related(programming, artificial_intelligence).
related(artificial_intelligence, data_science).
related(science, artificial_intelligence).
prerequisite(python_programming, machine_learning).
prerequisite(machine_learning, deep_learning).
prerequisite(algorithms_unlocked, clean_code).

% Taxonomy
subclass(fiction_book, book_item). subclass(academic_book, book_item).
subclass(programming_book, academic_book). subclass(fantasy_book, fiction_book).
property(book_item, can_be_catalogued). property(academic_book, has_learning_objectives).
property(programming_book, teaches_computing). property(fiction_book, imaginative_content).

% Borrowing history (dynamic predicate is declared in dynamic_knowledge.pl).
borrowed(student1, the_alchemist).

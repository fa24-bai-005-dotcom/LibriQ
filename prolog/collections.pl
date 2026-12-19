available_books(Books) :- findall(Book, available(Book), Raw), sort(Raw, Books).
books_by_genre(Genre, Books) :- bagof(Book, genre(Book, Genre), Books).
unique_authors(Authors) :- setof(Author, Book^author(Book, Author), Authors).

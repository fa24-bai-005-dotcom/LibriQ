% Inheritance with recursive ancestor lookup.
ancestor_class(Child, Parent) :- subclass(Child, Parent).
ancestor_class(Child, Ancestor) :- subclass(Child, Parent), ancestor_class(Parent, Ancestor).
inherited_property(Class, Property) :- property(Class, Property).
inherited_property(Class, Property) :- ancestor_class(Class, Parent), property(Parent, Property).

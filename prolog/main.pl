% LibriQ AIC372 entry point.
% Run from the project root with: swipl -q -s prolog/main.pl -g start

:- dynamic libriq_project_root/1.

% Resolve the project root from this file, not PowerShell's current folder.
:- prolog_load_context(directory, PrologDir),
   directory_file_path(PrologDir, '..', ProjectDir0),
   absolute_file_name(ProjectDir0, ProjectDir),
   retractall(libriq_project_root(_)),
   assertz(libriq_project_root(ProjectDir)).

% Shared helper for files stored in the project data directory.
libriq_data_file(Name, Path) :-
    libriq_project_root(Root),
    directory_file_path(Root, 'data', DataDir),
    directory_file_path(DataDir, Name, Path).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'facts.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'rules.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'inheritance.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'defaults.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'control.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'dynamic_knowledge.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'collections.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'explain.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'file_handling.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'tests.pl', ModuleFile),
   consult(ModuleFile).

:- prolog_load_context(directory, Dir),
   directory_file_path(Dir, 'interface.pl', ModuleFile),
   consult(ModuleFile).

% Saved librarian-managed facts are loaded only through the menu.
% This avoids consulting duplicate base facts at startup.

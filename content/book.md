# The Freak Book

> Learn FREAK from the first program to the compiler's insides, with every listing compiled and run before it was printed.

This is a book you read in order. It starts by installing the compiler and
printing one line, and it ends inside the compiler that printed it. Along the
way it teaches the language that ships today, shows where the next compiler
already behaves differently, and marks clearly the parts of FREAK that exist
only on paper so far.

If you want to look something up instead, the reference pages in the sidebar
are organised by topic. This book is organised by what you need to know next.

{{verified-summary}}

{{v4-snapshot}}

## Three kinds of statement

FREAK has two compilers and one specification, and they do not agree yet. The
book never blurs them.

| Mark | Means | Checked against |
|---|---|---|
| Listings | They work with the release: plain `freak build` (**V4**), or `--v3.5` where the badge says so | Each listing was built, run, and its output compared |
| Ordinary text | It describes **V3.5**, unless it says V4. The text is being moved to V4 | The listings beside it |
| **In V4** sections and boxes | The default compiler, **V4**, behaves this way | V4 in that same release, named on every page |
| **Planned** boxes | The specification describes it; no compiler runs it yet | The specification only. Treat it as a plan, not a promise |

[The introduction](book-introduction.html) explains each of these, and how the
checking works.

## Part I: First sortie

Everything you need to write small, complete programs.

- [Introduction](book-introduction.html): what FREAK is, the two compilers, and how to read this book
- [1. Getting started](book-getting-started.html): installing, checking the installation, your first program, your first project
- [2. A guessing game](book-guessing-game.html): a whole program built one step at a time
- [3. Pilots, values and types](book-pilots-and-types.html): names, numbers, truth values, and the rules that connect them
- [4. Tasks](book-tasks.html): defining work, passing values in, giving values back
- [5. Control flow](book-control-flow.html): choosing with `if` and `when`, repeating with counting, conditional and list loops

## Part II: Working with data

Text, your own types, and collections.

- [6. Words](book-words.html): writing, measuring, searching, splitting and parsing text
- [7. Shapes](book-shapes.html): types of your own, their fields, and what happens when you pass one around
- [8. Methods and `impl`](book-methods.html): tasks that belong to a shape
- [9. Lists](book-lists.html): growing, searching, sorting and walking a collection

Chapter 10, on bytes and bits, is still to be written.

## Part IV: Building programs

The first two chapters of this part are written.

- [14. Handling failure](book-handling-failure.html): sentinels, status values, `check result`, `process::exit` and `panic`
- [15. Program structure](book-program-structure.html): the namespace, how the standard library gets in, and projects of several files

## Still to be written

The remaining parts are planned and listed here so you can see where the book
is going. Their chapters appear in the sidebar as they are finished.

| Part | Chapters |
|---|---|
| II. Working with data | Bytes and bits |
| III. Ownership | What ownership is · The strict borrow checker in V3 · Meiya, the V4 borrow checker |
| IV. Building programs | A tour of the standard library · Input, output and the terminal · Network clients · Serving HTTP · TLS, crypto and randomness · Green tasks with oni · Calling C · Hangar · Testing · Tools around the compiler |
| V. Projects | A command-line tool · A squadron roster · A web service · A chat server · Using community packages |
| VI. The anime layer | Narrative syntax you can run · The audit suite |
| VII. The V4 language | Optional and fallible values · Routes and patterns · Doctrines, generics and `dyn` · Closures · Collections · Modules and packages · Concurrency · The advanced types · Build modes, voices and tests · Moving from V3.5 to V4 |
| VIII. Inside the compilers | How V3.5 works · How V4 works · Reading diagnostics · Contributing |
| Appendices | Reserved words · Operators · Command line · Types and conversions · Grammar · Glossary · Feature status · How this book is checked |

# The Freak Book: plan

The outline, the rules the book is written to, and what is done.

Status on 2026-12-03: Part I is written (introduction and five chapters) and
its V4 notes are pinned to the V4 preview in v0.16.0. Everything else below is
outline. The outline was refreshed for 0.16 on 2026-12-03: nine chapters are
new, legacy arrays fold into Lists, and Part VII became "The V4 language".

## What the book is

A tutorial read in order, in the manner of *The Rust Programming Language*:
it starts with installing the compiler and ends inside the compilers. It is
not a second reference. The reference pages in this repository stay organised
by topic; the book is organised by what a learner needs next.

One book covers both compilers:

- The body of every chapter teaches **V3**, the compiler people can install.
- **In V4** boxes and sections state where V4 differs, checked with the V4
  preview bundled in the pinned V3 release (`freak v4`).
- **Planned** boxes describe what the specification promises and no compiler
  runs.

## Rules the book is written to

1. **A statement that something works is backed by a program that ran.**
   Listings are `{{example:name}}` cards from `examples/`, built and run by the
   pinned V3 release with reviewed output.
2. **A statement that something is rejected is backed by the real diagnostic.**
   `{{diagnostic:name}}` cards come from `diagnostics/v3/`; the release must
   refuse the program and its message must contain the reviewed text.
3. **A statement about V4 is backed by the pinned snapshot.** `{{v4:name}}`
   cards come from `examples-v4/`, checked at the commit in `v4-snapshot.txt`.
   A V4 note describes that commit and nothing newer.
4. **Planned is never mixed with real.** Specification-only material goes in
   `> [!planned]` boxes, or in Part VII, which is planned from end to end.
5. **Surprising behaviour is shown, not hidden.** If V3 or V4 does something a
   reader would not expect, the chapter says so and shows it.
6. **Fenced `fk` fragments are for shape only.** The renderer labels them
   unverified. Anything that claims to run becomes an example.
7. **Lore below tech.** The vocabulary is FREAK's and the example names are
   pilots and squadrons, but no joke stands in front of an instruction.

### The shape of a chapter

- A title, a one-sentence lede, and a short list of what the chapter covers.
- Sections that each introduce one idea, with a listing, then the rule, then
  the mistake and its diagnostic.
- `## In V4`: differences at the pinned commit, each with a V4 card.
- `## Planned`: specification features that belong to the topic.
- `## Summary`, ending with a link to the next chapter.

### Voice

Second person, plain sentences, present tense. Explain the rule, then show it.
Name a term once in italics when it is introduced and use it consistently
afterwards. No semicolon-style asides, no rhetorical questions, no
exclamation marks outside program output.

### Example conventions

- Example files are prefixed `book_`; V4 examples are unprefixed in their own
  directory.
- `task main() { ... }` with no return type in V3 listings. V4 listings may
  use `-> int` and report a result in the exit code; since the 0.16 preview
  V4 prints values too, so new V4 listings can use `say`.
- `pilot mut` for every pilot that is reassigned. Every V3 listing in Part I
  also builds under `--strict-borrow`, checked by `strict_borrow: true` in its
  expectation. From Part II on, a listing that shows handle sharing may build
  in the default mode only: its text says so, and `strict_borrow: false`
  makes the verifier check that the strict build really refuses it. Every
  `book_` expectation states one or the other.
- Interactive programs are verified with reviewed `stdin`, and take any
  non-deterministic input (a secret, a time) from an argument when one is
  given, so that their output can be checked.

## Outline

Legend: **V3** runs on the release and will be verified. **V4** is to be
checked with the release's V4 preview when the chapter is written. **Planned** is
specification only. Bible sections are from `freak-full-bible.md`.

### Front matter

| Page | Status | Contents |
|---|---|---|
| Contents (`book`) | written | The three marks; table of contents |
| Introduction (`book-introduction`) | written | What FREAK is; V3, V4 and the bible; how each kind of statement is checked; the vocabulary; how the project is made |

### Part I: First sortie (written)

| # | Chapter | Covers |
|---|---|---|
| 1 | Getting started | Installer and what it installs; Clang; `freak doctor`; `freak upgrade`; hello; anatomy; the build report; first diagnostics; `run` / `build` / `check`; comments; `freak init`. **V4:** `freak v4`; `-> int` optional; no top-level statements; `say` prints values; semicolons accepted |
| 2 | A guessing game | `ask`, `pilot`, interpolation, `trim` / `parse_int` / `parse_status`, a secret from the clock, `if` chain, `repeat until`, `mut`, `break` / `continue`, arguments, making a program testable. **V4:** no `ask`; word pilots; the game's logic as scalars; `pilot mut` accepted |
| 3 | Pilots, values and types | Declaring, inference, annotations; `mut` and `fixed` and how far each mode enforces them; scope and shadowing; top-level pilots; the 54 reserved words, letter case, and the words that are used but not reserved; `int`, `num`, `bool`, `word`; no implicit conversion; the conversion table. **V4:** `fixed` enforced, num never stored in an int, `.to_int()`, no `to_num()`, case-sensitive keywords, no top-level pilots, no hex literals, named unknown names, inner shadowing, `uint` / `tiny` / `float` / `float32` / `char`. **Planned:** `big`, `num` as the default numeric type, tuples, fixed arrays |
| 4 | Tasks | Declaring and calling; parameters; `give back`; every path must give back; `void`; argument checking; copies; order and recursion; `main` and exit codes; the top level with a `main`; one namespace; `\|>`. **V4:** no arrow means `void`; named arguments; arrow bodies with a written type; `\|>` works. **Planned:** arrow bodies with an inferred type, `done`, generics, closures, visibility |
| 5 | Control flow | `if` (bool only, statement only); `when` (literal arms, first match, no exhaustiveness); `repeat N times`; `repeat until`; `training arc`; `for each` over lists; `break` / `continue`; FizzBuzz and Collatz. **V4:** all of it runs, `training arc` limit enforced; an arm after `_` is an error; `with growth` accepted and checked. **Planned:** patterns, `enumerate` |

Status marks below: **now** (writable on the pinned 0.16.0 release), **0.16.1**
(waits for that release, or has a section that does), **preview** (written
against the V4 preview), **V4** (waits for the V4 release). P1 to P3 is the
writing priority.

### Part II: Working with data

| # | Chapter | Covers | When | P |
|---|---|---|---|---|
| 6 | Words | Literals and escapes; length in bytes; methods incl. `split` and the 0.16 `std::string` helpers; indexing; the exact interpolation rules; `+` and `+=`; checked and unchecked parsing; `word_builder`. `{expr}` interpolation when 0.16.1 ships | now | P1 |
| 7 | Shapes | Declaring; constructing with every field named; fields; nesting; shapes are handles; `say` cannot print a shape | now | P1 |
| 8 | Methods and `impl` | `self` methods; `Shape::name`; constructors by convention; methods that change `self`; `impl Doctrine for` dispatches by name only | now | P1 |
| 9 | Lists | `List<T>`; literals and constructors; `push` / `pop` / `length` / indexing; `for each`; 0.16's `contains` / `join` / `==`; `list_sort_*`; lists of shapes; what a list cannot hold; the `array_*` handles as a closing section (was ch. 10) | now | P1 |
| 10 | Bytes and bits | `ByteBuffer`: writing, the read cursor, endianness, `slice`, `status()`, `release()`, binary files. Bitwise operators when 0.16.1 ships | now / 0.16.1 | P2 |

### Part III: Ownership

| # | Chapter | Covers | When | P |
|---|---|---|---|---|
| 11 | What ownership is | Copied and shared values; handles; V3's default mode keeps everything alive; why a language wants more | now | P2 |
| 12 | The strict borrow checker | `--strict-borrow`: moves, copy for scalars, both diagnostics, patterns that pass, known false positives | now | P2 |
| 13 | Meiya | V4's borrow checker: moves, `lend` / `lend mut`, drops, lifetimes, `Shared` / `Weak` (absorbs old ch. 32) | preview | P2 |

### Part IV: Building programs

| # | Chapter | Covers | When | P |
|---|---|---|---|---|
| 14 | Handling failure | Sentinels; status values; `parse_status()`; `ByteBuffer.status()`; `process::exit`; `panic`; one recommended convention until `result` | now | P1 |
| 15 | Program structure | One namespace; what `use` does; std loading through `std/std.toml`; name prefixes; several files | now | P1 |
| 16 | A tour of the standard library | The 18 std modules: math, string, convert, algorithm, json, version, time, random, crypto | now | P1 |
| 17 | Input, output and the terminal | `say`, `ask`, args, env, exit codes, `fs::`, ANSI colour, `NO_COLOR`. `say_err` / `write` when 0.16.1 ships | now / 0.16.1 | P1 |
| 18 | Network clients | `tcp::connect`, the `socket_*` family, `std::http` | now | P2 |
| 19 | Serving HTTP | `std::http_server`: event loop, keep-alive, workers, per-worker state | now | P2 |
| 20 | TLS, crypto and randomness | `std::tls` client and server, certificate checks, `std::crypto`, `std::random` | now | P2 |
| 21 | Green tasks with oni | `oni::summon`, parking sockets and sleep, limits; hyakki | now | P3 |
| 22 | Calling C | `extern [C, link= / load=]`, `std::ffi` types, `@link_name`, target-gated blocks, shipping a native library | now | P1 |
| 23 | Hangar | `hangar.toml`; init / add / install / update; locks; publishing with a changelog; wikis; std bundles. `search` / `tree` when 0.16.1 ships | now | P1 |
| 24 | Testing | Test programs and expectations; `freak test`; both backends; what `std::test` does today | now | P2 |
| 25 | Tools around the compiler | `freak doctor`, `--timings`, the run cache, editor setup, `freak lsp` | 0.16.1 | P3 |

### Part V: Projects

Each project is one chapter that builds a complete program in steps, like
Chapter 2, with a final listing verified end to end.

| # | Chapter | Program | When | P |
|---|---|---|---|---|
| 26 | A command-line tool | A text report: arguments, reading a file, counting, coloured output, exit codes | now | P1 |
| 27 | A squadron roster | Shapes, methods and lists together: build a roster, total it, find and sort | now | P2 |
| 28 | A web service | A small JSON API on `std::http_server`, `std::json` and `fs::`, then served over TLS | now | P2 |
| 29 | A chat server | TCP sockets with one oni per client (replaces the line server) | now | P3 |
| 30 | Using community packages | `hangar add` akuma, emaki and michi at pinned versions; package wikis; vendored for verification | now | P3 |

### Part VI: The anime layer

| # | Chapter | Covers | When | P |
|---|---|---|---|---|
| 31 | Narrative syntax you can run | `training arc`, `eventually`, annotations, the anime operators, the truth-value aliases, the build quotations | now | P3 |
| 32 | The audit suite | `foreshadow` / `payoff`, `for science,`, `trust me`, `deus_ex_machina` | now | P3 |

### Part VII: The V4 language

The V4 preview runs most of what this part was planned to describe. Chapters
33 to 37 are written against it, with V3.5 workarounds named. The rest waits
for tier 4 (modules, packages) or tier 5 (bible-only features).

| # | Chapter | Bible | When | P |
|---|---|---|---|---|
| 33 | Optional and fallible values: `maybe`, `result`, `?`, `or else`, `check` | §1.4, §1.10 | preview | P2 |
| 34 | Routes and patterns: payloads, `@repr`, `when` over tuple / array / payload patterns, exhaustiveness, `check route` | §1.14, §1.7, §5.3 | preview | P2 |
| 35 | Doctrines, generics and `dyn` | §1.6, §1.11 | preview | P2 |
| 36 | Closures (and iterators where they land) | §1.8, §7.5 | preview | P2 |
| 37 | Collections: `Map`, `Set`, tuples, fixed arrays, list destructuring | §1.3, §1.4, §7.4 | preview | P2 |
| 38 | Modules, visibility and packages | §1.13, §6, §17.4, §17.5 | V4 | P3 |
| 39 | Concurrency: squadrons, `sortie` / `debrief`, `formation`, `Comms`, `wingman` | §3 | V4 | P3 |
| 40 | The advanced types: `power<N>`, `prob[lo..hi]`, `causality<T>`, `mood` | §2 | V4 | P3 |
| 41 | Build modes, voices and tests | §12, §14, §7.17 | V4 | P3 |
| 42 | Moving from V3.5 to V4: every difference and its rewrite, porting a package (replaces appendix G) | | V4 | P1 then |

### Part VIII: Inside the compilers

| # | Chapter | Covers | When | P |
|---|---|---|---|---|
| 43 | How V3.5 works | One concatenated program; lexer, parser, checker, emitters; the IRBuilder backend; the C seed and the fixed point | now | P3 |
| 44 | How V4 works | The crates; lex to Meiya to LLVM; queries; self-hosting stages; the V3.5 seed path | now | P3 |
| 45 | Reading diagnostics | V3.5's formats and error codes; V4's coded diagnostics; the borrow-checker voices; targeted hints | now | P3 |
| 46 | Contributing | The repository's gates, the conformance audit, changelog fragments, how this book is verified | now | P3 |

### Appendices

| | Appendix | Contents |
|---|---|---|
| A | Reserved words | The 54 V3 words (48 keywords and 6 truth literals), the multi-word keywords, what each is for, V4's case rule |
| B | Operators | Precedence, type rules, the anime operators |
| C | The command line | Every `freak` and `hangar` command and flag |
| D | Types and conversions | Every type in V3 and every conversion |
| E | Grammar | The V3 grammar |
| F | Glossary | FREAK's vocabulary and the usual term for each |
| G | From V3 to V4 | Folded into chapter 42 |
| H | Feature status | Each language feature: V3, V4 preview, or planned |
| I | How this book is checked | The three lanes, the pins, how to re-run them |

## Writing order

0. Housekeeping: V4 pin moved to the 0.16.0 preview, Part I's V4 notes
   rewritten (done 2026-12-03).
1. Data (P1): 6, 7, 8, 9, 14, 15.
2. Real programs (P1): 16, 17, 22, 23, 26.
3. The rest of today's language (P2): 10, 11, 12, 18, 19, 20, 24, 27, 28.
4. V4 preview (P2): 13, 33 to 37.
5. P3 chapters, plus 25 and the 0.16.1 sections once 0.16.1 ships.
6. At the V4 release: 38 to 42, and one pass that makes V4 the body of the
   book and V3.5 the boxes.

## Decisions

Settled:

1. **Where the book appears.** freaklang.dev `/book` redirects to
   `/docs/v3/book`, which reads this repository's fragments. The site's old
   `chapters.ts` is no longer routed and can be deleted.
2. **The V4 pin.** V4 notes are checked with the V4 preview inside the pinned
   V3 release (`freak v4`), so `v4-snapshot.txt` is that release's commit and
   readers can rerun every V4 listing. Moving the V3 pin moves the V4 pin.
3. **`task main()` or `task main() -> void`.** V4 checklist decision 13: no
   return type means `-> void`, in V4 as in V3. The book keeps the short form.
4. **Translations.** The book stays English only until its text settles.
5. **Part VII.** Chapters whose features run on the V4 preview are written
   against it now; the rest wait for V4.
6. **Is a pilot mutable by default?** Yes. V4 checklist decision 14 follows
   bible §1.1: ordinary `pilot` is mutable in both compilers' default modes,
   `pilot mut` is a synonym, `fixed pilot` is immutable. The book still writes
   `pilot mut` for every pilot it reassigns, as a signal to the reader. Since
   0.16.0, V3's `--strict-borrow` no longer requires it (checked 2026-12-03).
7. **The V4 flip.** The body keeps teaching V3.5 until the V4 release, then one
   pass swaps the roles.

## Found while writing Part I

Things the checks turned up that are not the book's to fix. Each was
reproduced with the pinned release or the pinned V4 commit, on Linux x64. No
listing has been run on Windows or macOS; statements about those systems in
Chapter 1 come from reading the installer scripts, not from running them there.

### V3 0.14.2 behaviour that differs from the reference pages

| Reference page says | The release does |
|---|---|
| `for each` is rejected (`control-flow.md`, `not-in-v3.md`, `conformance.md`, `tutorial-first-program.md`) | `for each x in list` works over a `List<T>` |
| A bare `{ }` block does not create a scope (`control-flow.md`) | A pilot declared in any block ends with it |
| `when` arms are expressions compared for equality (`control-flow.md`) | An arm must be a literal or `_`: `when case must be a literal or '_'` |
| With a `main`, top-level statements run first (`tasks.md`) | They are not run at all; only top-level declarations take effect |
| `pilot`, `Pilot` and `PILOT` are the same token (`language-basics.md`, `index.md`) | All are reserved, but a single-word keyword works only in lowercase; `Pilot x = 1` is a syntax error. The two-word keywords `Give Back`, `For Each` and `Training Arc` do work in any case |
| There is no negative literal (`language-basics.md`, `operators.md`) | `-5` works as an initialiser, argument and operand |
| `.length()` counts characters (`words.md`) | It counts bytes: a word holding one accented letter has length 2 |

### V3 0.14.2 defects and sharp edges

| What | Detail |
|---|---|
| `TRUE`, `Yes` and other capitalised truth literals | Accepted, and evaluate to `false` |
| `panic(...)` on the LLVM backend, Linux x64 | Fails to link: undefined reference to `freak_llvm_panic`. Works with `--c` |
| Integer division by zero | Unchecked: killed by a signal with a runtime zero, a meaningless value with a constant zero |
| A program with no `main` and no top-level statements, for example `task Main()` | Builds and exits 0 without a diagnostic |
| `freak run` | Cannot pass arguments to the program |
| `--strict-borrow` and an int pilot initialised from an expression | Passing it to a task marks it as moved; the next use is refused with `Shirogane. You gave this away`. An int initialised from a literal is copied as expected |
| `parse_status()` | Sticky: it keeps the last failure until `parse_clear_status()` is called, so a later successful parse still reads as failed |
| `to_int()` and `to_num()` on a word | Parse a leading numeric prefix and ignore the rest: `"12abc".to_int()` is 12, with no status set |
| `give` and `back` as pilot names | Accepted, and then `say give` followed on the next line by `back = 3` is read as `give back`: the two-word keyword is joined across a line end |
| `install.sh` | Adds the `PATH` block only to startup files that already exist. With no `.zshrc`, `.bashrc` or `.bash_profile` (a new macOS account), nothing is added and a new terminal does not find `freak` |
| The bible's own status lines | Say `launch` ships (section 6) and `maybe<T>` is implemented (section 1.4). The release rejects `launch task f()` and `pilot m: maybe<int>` |

### V4 at `7c9a1f3c` (historical: most of these were fixed by the 0.16.0 preview)

| What | Detail |
|---|---|
| `training arc ... max N sessions` | The limit is type-checked and not enforced; the loop runs until the condition is true |
| `\|>` | Accepted and left out of the generated program |
| An unknown name, and `task main()` without a return type | Reported only by code generation, as `native type not yet supported: unknown` |
| `pilot mut` | Rejected as `unsupported local pattern` |
| Shadowing in an inner block | Rejected as a duplicate local |
| A pilot named `sessions` | Accepted, and then breaks the parse of a `training arc` heading that uses it |
| Capitalised truth literals (`TRUE`, `Yes`) | Literals that mean true, where V3 reads them as false. V4 is right; programs that relied on V3 change meaning |
| Semicolons | Accepted as statement separators, where V3 rejects them |
| `uint`, `tiny`, `float`, `float32`, `char` and their literal suffixes | Build and run, ahead of V3. `big` is recognised and cannot be built |
| Named arguments | Build and run, ahead of V3 |
| `training arc ... with growth` | Accepted, and a body that cannot change the condition's pilot is refused |
| An `if` / `else if` / `else` chain in which every branch gives back | Does not build: `mir cfg unreachable live block`. Works when the last case follows the chain |
| A num where an int is required (initialiser, assignment, argument, return) | Accepted, and the fraction is dropped without a message. V3 rejects each |
| `0xFF` | Read as `0` with no diagnostic. V3 reports `unknown binding 'xFF'` |
| `fixed pilot` | Accepted and reassignable |
| A task with no return type | Any task, not only `main`, fails as `native type not yet supported: unknown` |
| Top-level `pilot`; top-level `fixed pilot` | The first is a syntax error (the bible allows only declarations and constants at root). The second fails in code generation: `native symbol values currently support only task pointers` |
| `to_num()`, `to_int()` and the other conversion methods | Missing: `int offers no method to_num` |
| A `when` arm after `_` | An error (`unreachable when arm`), where V3 accepts it silently. V4 is right |
| Storing a `void` result; a task inside a task | Rejected only by code generation, with `not yet supported` wording |
| A num as the `training arc` session limit | Accepted. V3 requires an int |
| `task f(x: int) -> int => x * x` | Builds and runs, ahead of V3. The bible's form without a return type does not |

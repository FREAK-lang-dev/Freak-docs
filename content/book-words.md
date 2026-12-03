# Words

> Write text, measure it, search it, change it, take it apart, and turn it into numbers and back.

Chapter 3 introduced the `word`: text in double quotes, joined with `+`, with
pilots filled in by `{name}`. This chapter goes back over it properly:

- writing a word: escapes, and the one byte a word cannot hold
- what `length()` counts, and what that means for text outside ASCII
- the methods: trimming, case, searching, replacing, cutting out a piece
- splitting a word into a list and joining it back
- comparing words
- the exact rules of interpolation
- building a word from pieces, cheaply
- turning words into numbers, checked and unchecked
- the word tasks in the standard library

## Writing a word

A word literal is text between double quotes. A backslash starts an *escape*,
a way to write a character that is awkward or impossible to type between the
quotes:

{{example:book_words_literals}}

| Escape | Means |
|---|---|
| `\n` | a new line |
| `\t` | a tab |
| `\r` | a carriage return |
| `\"` | a double quote |
| `\\` | a backslash |
| `\{` and `\}` | a brace, where it would otherwise start interpolation |
| `\xNN` | the byte with the hexadecimal value `NN` |

`\x46` is the byte 70, which is the letter `F`. You will rarely spell letters
this way. Its real use is the escape byte `\x1b`, which starts the colour codes
of a terminal. Chapter 17 uses it.

There is one byte a word cannot hold, the zero byte. V3 stores words the way C
does, with a zero byte marking the end, so a word with a zero inside it would
be cut short. The compiler refuses the escape instead:

{{diagnostic:book_nul_escape}}

A word that needs to carry arbitrary bytes, a zero included, is a
`ByteBuffer`. Chapter 10 covers it.

## Length counts bytes

`length()` gives the size of a word in *bytes*, the units in which the text is
stored. FREAK stores text as UTF-8, where each ASCII character, the unaccented
Latin letters, digits and common punctuation, takes one byte, and every other
character takes two, three or four.

{{example:book_words_length}}

`Valkyrie` is eight ASCII letters and eight bytes. `Café` is four characters,
but `é` takes two bytes, so its length is 5. When you need the number of
characters, `string_char_count` from the standard library counts them.

Indexing works in bytes too. `plain[0]` and `plain.char_at(4)` each give back
a word holding the byte at that position, counting from 0. On ASCII text a
byte is a character, so these do what you expect. On other text they can cut a
character in half.

> [!warn]
> Index into a word only when you know its text is ASCII: a callsign, a code,
> a number. `"Café".char_at(3)` gives back half of the `é`, which prints as a
> replacement character or as nothing at all, depending on your terminal.

## Methods

A word has methods, called with a dot after the word. None of them changes the
word it is called on. Each gives back a new value.

{{example:book_words_methods}}

| Method | Gives back |
|---|---|
| `trim()` | the word without spaces, tabs and new lines at either end |
| `to_upper()`, `to_lower()` | the word with ASCII letters changed to that case |
| `contains(part)` | `true` if `part` appears anywhere in the word |
| `starts_with(part)`, `ends_with(part)` | `true` if the word begins or ends with `part` |
| `replace(old, new)` | the word with every `old` replaced by `new` |
| `substring(start, count)` | `count` bytes, starting at byte `start` |
| `repeated(n)` | the word `n` times over |
| `split(separator)` | a list of the pieces between separators |

The calls chain, because each one gives back a word: the first line trims the
text and keeps the result, and every later line works on that.

`substring` takes a start and a **length**, not a start and an end.
`callsign.substring(3, 4)` is four bytes from position 3: `kyri`. Many
languages use an end position here, so this is a common slip.

Calling a method a word does not have is a type error. The message says
"non-shape" because methods you write yourself belong to shapes, which come in
the next chapter:

{{diagnostic:book_word_no_method}}

## Splitting and joining

`split` cuts a word at every occurrence of a separator and gives back the
pieces as a `List<word>`. `join` on a list does the reverse.

{{example:book_words_split}}

`names.length()` is the number of pieces, `for each` visits them in order, and
`join(" / ")` puts them back together with a new separator between them.
Lists have their own chapter, Chapter 9. For now, a list is a sequence you can
count, index and loop over.

## Comparing words

`==` and `!=` compare the contents of two words, so two words built in
different ways are equal when they hold the same text. `<`, `>`, `<=` and `>=`
order words byte by byte, the way a dictionary orders them, with one
difference:

{{example:book_words_compare}}

`"b" < "abc"` is false because the first bytes already differ, and `b` comes
after `a`. The difference from a dictionary is case: every uppercase ASCII
letter comes before every lowercase one, so `"Zulu"` sorts before `"alpha"`.
To sort without regard to case, compare `to_lower()` copies.

## Interpolation, exactly

`{name}` inside a word is replaced by the value of `name`. Here are the full
rules:

{{example:book_words_interpolation}}

- Between the braces goes a *path*: a name, optionally followed by `.field`
  steps into a shape, such as `lead.callsign`. Shapes are the next chapter's
  subject.
- The value must be a `word`, `int`, `num` or `bool`. A shape or a list cannot
  be interpolated whole:

{{diagnostic:book_interpolation_list}}

- Anything else between the braces is an error, including a calculation like
  `{sorties + 1}`, a call like `{count()}`, and spaces such as `{ sorties }`.
  Chapter 3 showed the message.
- `\{` and `\}` print braces. An empty `{}` and a lone `}` print as they are.
- The name must exist. A misspelling is caught when the program is checked:

{{diagnostic:book_interpolation_unknown}}

When you want a calculated value in the middle of a word, work it out into a
pilot first and interpolate the pilot.

## Joining words with `+`

`+` joins two words into a new one. `+=` appends to a word pilot. The book
declares such a pilot `mut`, as it does every pilot that changes.

{{example:book_words_concat}}

`+` takes two words. A number on either side is a type error, as Chapter 3
showed, so convert it with `to_word()` first. Interpolation is usually the
neater way to put a number in a word. `to_word()` and `+` are for when the
pieces are already words, or when you are building one in a loop.

A whole num converts without a fraction: `4.0` becomes `4`.

## Building a word from many pieces

Every `+` makes a new word and copies both sides into it. In a loop that adds a
piece each time, that copying grows with the word. For a few pieces it does
not matter. For thousands it does, and `word_builder` is the answer.

{{example:book_words_builder}}

`word_builder::new()` gives back a *handle*, a number that stands for a buffer
the runtime keeps for you. `append` adds a word to it, `append_int` adds a
number, and `length` reports the size so far. `finish` turns the buffer into a
word and frees it, so the handle must not be used again afterwards.

| Call | Does |
|---|---|
| `word_builder::new()` | a new, empty builder |
| `word_builder::with_capacity(n)` | a builder with room for `n` bytes already reserved |
| `word_builder::append(b, w)` | adds the word `w` |
| `word_builder::append_int(b, n)` | adds the number `n` as text |
| `word_builder::append_char(b, code)` | adds the character with code `code` |
| `word_builder::length(b)` | the size so far, in bytes |
| `word_builder::clear(b)` | empties the builder and keeps its memory |
| `word_builder::finish(b)` | the finished word; the builder is gone |
| `word_builder::discard(b)` | frees the builder without making a word |

## From words to numbers

Text that arrives from a person, a file or the network is a word, even when it
holds a number. There are two ways to convert it, and they differ in what they
do with bad input.

{{example:book_words_parse}}

`parse_int()` reads the whole word as a whole number. If the word is not one,
it gives back 0 and sets a *parse status*, which `parse_status()` reads: 0
means the last parses all worked, and anything else means one failed. That is
how you tell a real `"0"` from a failure. `parse_num()` does the same for
decimal numbers.

The status is *sticky*. Once a parse fails, the status stays failed through any
number of later successful parses, until `parse_clear_status()` resets it. The
listing shows a good parse of `"7"` still reporting the earlier failure.
Check the status straight after the parse you care about, and clear it before
the next one.

`to_int()` and `to_num()` are the unchecked pair. They read as much of a
number as they find at the start of the word and ignore the rest. `"12abc"`
becomes 12 and `"abc"` becomes 0, and nothing records that anything was
wrong. Use them only on text you produced yourself.

> [!note]
> `parse_int()` does not trim. `" 42 "` fails, because a space is not a digit.
> Call `trim()` first on anything a person typed, as the guessing game in
> Chapter 2 did.

## The standard library's word tasks

The standard library adds more word tasks in `std/string.fk`. They are
ordinary tasks, not methods, so the word is the first argument. They are loaded
automatically and need no `use` line.

{{example:book_words_stdlib}}

| Task | Gives back |
|---|---|
| `string_reverse(s)` | the characters in reverse order; UTF-8 safe |
| `string_char_count(s)` | the number of characters, not bytes |
| `string_center(s, width, pad)` | `s` padded on both sides to `width` |
| `string_pad_left(s, width, pad)`, `string_pad_right(...)` | `s` padded on one side to `width` |
| `string_strip_prefix(s, p)`, `string_strip_suffix(s, p)` | `s` without `p` at its start or end, if it was there |
| `string_index_of(s, part)`, `string_last_index_of(s, part)` | the byte position of the first or last `part`, or -1 |
| `string_count(s, part)` | how many times `part` appears, overlaps included: `"aaaa"` holds `"aa"` three times |
| `string_trim_left(s)`, `string_trim_right(s)` | `s` trimmed on one side |

Some of these overlap with methods. Where both exist, prefer the method: it is
built into the compiler and works under `freak check`. One overlap is a trap:
`string_substring(s, start, end)` takes an *end* position, where the method
`substring` takes a length.

The [words reference](words.html) lists every method and task with its exact
signature.

## In V4

V4's words are its own design, and the preview already has the core of them.
One difference shows up at once: `length()` counts characters, not bytes.

{{v4:words}}

`contains`, `starts_with`, `substring`, `+=` and `==` work as in V3. Several
methods V3 has are not in the preview yet, `trim` among them:

{{v4:word_trim}}

`to_upper`, `to_lower`, `replace`, `repeated`, `split`, `parse_int` and
`char_count` are missing the same way. `"42".to_int()` exists, and gives back
a `maybe<int>` rather than an int, which Chapter 33 explains.

## Planned

> [!planned]
> The specification describes `slice(from, to)` with an end position, a
> `chars()` iterator over characters, and a `char` type for one character.
> V3 has none of these. V4 has `char` already, as Chapter 3 showed.

> [!planned]
> The specification makes `{...}` take any expression, so `{sorties + 1}` would
> work. 0.16.0 does not accept it; the compiler's main branch does, for the
> next release.

## Summary

A word is UTF-8 text. `length()` and indexing count bytes, which equal
characters only for ASCII, and `string_char_count` counts characters. Methods
never change a word; they give back new values. `substring` takes a start and
a length. `split` and `join` convert between a word and a list. `==` compares
contents and `<` orders byte by byte, with uppercase before lowercase.

Interpolation takes a name or a `.field` path of a word, int, num or bool, and
nothing else. `+` joins words only, so convert numbers with `to_word()`, and
use `word_builder` when you build a long word in a loop. `parse_int()` and
`parse_num()` are checked through a sticky `parse_status()`; `to_int()` and
`to_num()` are not checked at all.

[Chapter 7](book-shapes.html) introduces shapes, the types you define
yourself.

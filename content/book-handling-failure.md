# Handling failure

> Tell the caller that something did not work, decide what to do about it, and stop the program when nothing else makes sense.

Things go wrong in every real program. A person types `lots` where a number
should be, a file is missing, a search finds nothing. The specification's
answer is `maybe<T>` and `result<T, E>`, types that carry either a value or
the reason there is none. V3 does not have them, apart from one narrow form
for reading files. This chapter shows how V3 programs handle failure instead,
and the habits that will carry over when `result` arrives:

- sentinel values, such as `-1` and `""`
- checked parsing with `parse_status()`
- values that record their own failures: `ByteBuffer` and the JSON parser
- a shape that carries a value and whether it worked
- `check result` over a file read
- stopping the program with `process::exit` and `panic`
- which of these to reach for

## Two kinds of failure

It helps to separate two cases.

Some failures are *expected*: they come from the world outside the program.
Input is wrong, a file is not there, a lookup finds nothing. A correct program
meets them all the time and has to carry on, so the code that noticed the
problem tells its caller, and the caller decides.

Others are *mistakes*: a state the program should never reach if it is
written correctly, such as a formation slot that does not exist. There is
nothing sensible to carry on with, and the fastest way to find the bug is to
stop at once with a message.

Most of this chapter is about the first kind. The last sections cover the
second.

## Sentinels

The oldest way to report "no answer" is to give back a value a real answer can
never be. Such a value is called a *sentinel*. A position in a list is never
negative, so `-1` can mean "not found". A wingman's callsign is never empty, so
`""` can mean "none".

{{example:book_failure_sentinels}}

The standard library uses the same convention: `string_index_of` gives back
`-1` when the part is not there, as the last line shows.

Sentinels are cheap and need nothing new, which is why the compiler's own
source is full of them. Their weakness is that nothing makes the caller check.
Forget the `if missing == -1` and the program carries on with `-1` as if it
were a slot, and fails later somewhere else. Write the check right after the
call, and say in a comment on the task which value is the sentinel.

A sentinel only works when there is a value to spare. A task that gives back
any int, negative ones included, has no room for one, and needs one of the
other patterns below.

## Checked parsing

Chapter 6 introduced `parse_int()` and its *parse status*. It is the pattern
to use on anything a person typed:

{{example:book_failure_parse}}

Given the four lines `40`, `lots`, ` 35 ` and an empty line, it skips the two
that are not numbers and adds up the rest. `trim()` first, because
`parse_int()` refuses spaces. Then check `parse_status()` straight away, and
clear it before the next parse, because the status is sticky: one failure
stays recorded through any number of later successes.

## Values that record their failures

Some values keep their own status, so that a run of operations can go ahead
and be checked once at the end.

A `ByteBuffer` reading past its last byte does not stop the program. It gives
back 0 and sets its `status()`:

{{example:book_failure_bytes}}

`status()` is 0 while everything has worked. Like the parse status, it stays
set until `clear_status()` resets it, so you can read a whole record and look
once. The [standard library reference](stdlib.html#bytebuffer) lists the rest
of its methods.

The JSON parser in the standard library works the same way. `json_parse` does
not stop the program on bad text, and `json_ok()` says whether the text was
valid JSON:

{{example:book_failure_json}}

`json_last_error()` says what was wrong, and `json_error_pos()` says where, as
a byte position in the text.

## A shape that says whether it worked

When a task has no spare value for a sentinel, or the caller needs to know
*why* something failed, give back a shape that carries everything: whether it
worked, the value, and the reason if it did not.

{{example:book_failure_outcome}}

`fuel_reading` checks two things, that the text is a number and that the
number is in range, and gives a different reason for each. The caller looks at
`good` before it touches `value`. A value from a failed reading is a
placeholder and means nothing.

This is the pattern the book recommends for your own tasks until `result`
arrives. It is a `result` in all but name, so code written this way changes
little when it moves to V4: `good`, `value` and `reason` become `ok(value)` and
`err(reason)`.

The field cannot be called `ok`. `ok` is a keyword in V3, kept for
`check result`, and a keyword cannot name a field:

{{diagnostic:book_ok_field}}

## Reading files: `check result`

`fs::read` gives back a file's contents, and stops the program with exit code 1
if it cannot open the file. Checking `fs::exists` first avoids that in most
cases, but not all: a file can exist and still be unreadable. For the full
answer, V3 has one form of `check result`, over the value of
`fs::read_checked`:

{{example:book_failure_files}}

`check result` takes a checked read and exactly two arms. The `ok(text)` arm
runs when the file was read, with `text` holding its contents. The
`err(reason)` arm runs when it was not, with `reason` saying why. The braces
around each arm's body are required. An empty file is a success with no text,
which a missing file is not.

That is the only thing `check result` accepts. It cannot check a value of any
other kind:

{{diagnostic:book_check_result_other}}

And a checked read has to be checked where it is made. You can keep it in a
pilot for a moment and check that, but you cannot give it back or pass it on:

{{diagnostic:book_checked_read_given_back}}

The usual shape of a program, then, is a task that does the `check result` and
turns the outcome into one of the other patterns: a word and a sentinel, or a
shape like `Reading`.

## Stopping the program

### `process::exit`

`process::exit(code)` ends the program at once. The *exit code* is a number
the program hands back to whatever started it, a shell or a script or a build
tool. By convention 0 means success and anything else means failure.

{{example:book_failure_exit}}

This program prints two lines and exits with code 3. In a shell, `echo $?`
straight afterwards prints `3`. Use different codes for different failures when
a script will act on them.

`process::exit` is for the expected kind of failure at the top of a program,
in `main` or close to it: a missing argument, an input file that cannot be
read. Deep inside a task it is usually the wrong tool, because it takes the
decision away from every caller in between.

### `panic`

`panic(message)` is for mistakes. It prints `PANIC:` and the message to the
error stream and ends the program with exit code 101:

{{example:book_failure_panic}}

The first two calls give back words. The third asks for slot 5, which does not
exist, and the program stops: `never printed` is never printed. The panic
message goes to the error stream, not to standard output, so the output of the
program is the two lines `lead` and `wing`, and the terminal shows this after
them:

```text
PANIC: no formation slot 5

 --> book_failure_panic.fk:6:14
  |
6 |         _ -> panic("no formation slot {slot}")
  |              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = Task: slot_name
```

The program exits with status 101. Built with `--v3.5` it prints only the first
line and exits with 1.

Notice that `slot_name` has no `give back` after the `when`. The compiler knows
that `panic` never comes back, so an arm that panics counts as an end to that
path, as a `give back` would.

The program also stops by itself for some mistakes. An index past the end of a
list stops it with exit code 1, as Chapter 9 showed, and so does `fs::read` on
a file it cannot open.

## Which to use

| Situation | Use |
|---|---|
| A search or lookup that may find nothing, with a spare value | a sentinel: `-1`, `""` |
| Text a person typed that should be a number | `parse_int()` and `parse_status()` |
| A file that may be missing or unreadable | `check result` over `fs::read_checked` |
| A task of your own that can fail for a reason worth telling | a shape with `good`, `value` and `reason` |
| A failure `main` cannot get past | `process::exit` with a non-zero code |
| A state that means the program has a bug | `panic` |

In every case except the last two, the code that finds the problem tells its
caller and lets the caller decide. That is the habit that matters, and it is
the one `result` will make the compiler enforce.

There is no `?` in V3 to pass a failure up automatically:

{{diagnostic:book_question_mark}}

## In V4

V4 has the real thing. A task can give back a `result<int, word>`, built with
`ok(...)` or `err(...)`, and `?` after a call gives back the `err` to the
caller at once, or unwraps the `ok`:

{{v4:failure_result}}

`check result` works on any result, not only a file read. `maybe<T>` holds a
value or `nobody`, `or else` supplies a fallback, and `check` takes a maybe
apart with a `got` arm and a `nobody` arm:

{{v4:failure_maybe}}

Note that the `got` arm is written `got s`, without parentheses, where the
`ok` and `err` arms of `check result` take them. Chapter 33 covers `maybe` and
`result` in full.

## Planned

> [!planned]
> The specification makes `maybe<T>` and `result<T, E>` the way every fallible
> task reports failure, with `?` and `or else` to pass failures on or replace
> them. V3 has only `check result` over `fs::read_checked`. V4 has `maybe`,
> `result`, `?`, `or else` and `check` already.

## Summary

V3 handles expected failures by telling the caller: a sentinel such as `-1` or
`""`, the sticky `parse_status()` after `parse_int()`, a `status()` kept on a
`ByteBuffer`, `json_ok()` after `json_parse`, or a shape you write yourself
that carries whether it worked, a value and a reason. `ok` is a keyword, so
that field needs another name. `check result` over `fs::read_checked` tells a
missing file from an empty one, with an `ok(text)` arm and an `err(reason)`
arm, and works on nothing else.

`process::exit(code)` ends the program with an exit code, for failures `main`
cannot get past. `panic(message)` ends it with exit code 1 and a message on the
error stream, for mistakes. The compiler knows a panic ends its path.

[Chapter 15](book-program-structure.html) splits a program across several
files.

# A guessing game

> Build a complete program, one small step at a time: it picks a number, you guess, it tells you higher or lower.

This chapter does not explain features in order. It builds something, and
introduces each feature at the moment the program needs it. You will use
pilots, input, conversion from text to numbers, comparison, and loops. The
chapters after this one explain each of them thoroughly; here the aim is to see
them working together.

The game is a classic. The program picks a secret number from 1 to 100. You
type a guess. The program answers "too low" or "too high", and you guess again
until you find it. A finished session looks like this:

```text
Guess the number! It is between 1 and 100.
Your guess: 50
Too high.
Your guess: abc
'abc' is not a number from 1 to 100. Try again.
Your guess: 25
Too low.
Your guess: 37
Too low.
Your guess: 42
You got it in 4 guesses!
```

## Setting up

Create a project for the game and move into it:

```sh
freak init guess
cd guess
```

Open `src/main.fk` and delete what is there. Each step below replaces the
file's contents. Run each one with `freak run` and see it work before going
on.

## Step 1: asking for a guess

Start with the part that talks to the player: print a greeting, ask for a
guess, and repeat it back.

{{example:book_guess_input}}

There are two new things here.

```fk
    pilot guess = ask("Your guess: ")
```

`pilot` creates a named value. FREAK calls it a pilot, where other languages
say variable. The name is `guess`, and the value comes from the right of the
`=` sign.

`ask` prints its prompt, waits for the player to type a line and press Enter,
and gives back what was typed. The prompt is not followed by a new line, so the
player types on the same line as the question. What comes back is a *word*,
FREAK's type for text. So `guess` holds a word.

```fk
    say "You guessed: {guess}"
```

Inside a word, a name in braces is replaced by that pilot's value. This is
called interpolation, and it is the usual way to mix values into output.

Look at the boxes under the listing. *Typed at the prompts* is the input the
program was given when this book checked it. *Program output* is what the
program itself printed. On your screen you would see `Your guess: 50` and then
`You guessed: 50` on the next line. In the output box they run together,
because the `50` and the Enter that followed it were typed by the player. They
were never printed by the program, so they are not in its output.

## Step 2: from a word to a number

The player typed `50`, but the program has the word `"50"`: two characters, a
five and a zero. You cannot compare a word with a number. FREAK will not
convert between them unless you ask, so ask.

{{example:book_guess_parse}}

Two method calls are chained on the first new line:

```fk
    check text.trim().to_int() {
```

A dot after a value calls a *method*, an operation that belongs to that type of
value. `text.trim()` gives back the word with spaces removed from both ends, in
case the player typed ` 50 `. Then `.to_int()` tries to read that word as a
whole number. FREAK's type for whole numbers is `int`.

You never wrote a type. FREAK works out that `text` is a word and `guess` is an
int from the values they are given. The types are still there and still
checked. They are inferred.

### When the player does not type a number

The check ran this step with the input `fifty`, which is not a number, and the
program said so. This is the part that deserves attention:

```fk
        got guess -> {
            pilot doubled = guess * 2
            say "Twice your guess is {doubled}."
        }
        nobody -> say "'{text}' is not a whole number."
```

Not every word is a number, so `to_int()` does not give back a plain int. It
gives back a `maybe<int>`: either a number or nothing. `check` looks inside.
If there is a number, the `got` arm runs and names it `guess`. If there is
nothing, the `nobody` arm runs. You cannot reach the number without saying what
happens when there is none.

When a stand-in value will do, `or else` is shorter:
`text.to_int() or else 0` is the number, or `0` when there is none.

> [!note]
> This program and the finished game need V4, the default compiler since 0.17.0.
> With `--v3.5`, `to_int()` gives back a plain int and reads `"12abc"` as `12`;
> V3.5 programs use `parse_int()` and `parse_status()` instead.

### Interpolation takes expressions

In the `got` arm, the program doubles the guess before printing it:

```fk
            pilot doubled = guess * 2
            say "Twice your guess is {doubled}."
```

You can also write `{guess * 2}` inside the word: since 0.16.1 braces take a
calculation or a call as well as a name. Giving the value a name first is often
easier to read, and it is what this program does.

## Step 3: a secret number

The game needs a number the player cannot predict. Since 0.16.0 V3 has a
random-number library, `std::random`, but this step takes its unpredictability
from the clock, which needs no library at all and shows how a namespaced
builtin works.

{{example:book_guess_secret}}

`time::monotonic_ns()` gives back the number of nanoseconds on a clock that
only moves forward. The two colons separate a *namespace* from a name:
`time` is a group of built-in operations to do with clocks, and `monotonic_ns`
is one of them. You will meet `process::` shortly.

The value is large, and at the moment a person starts a program its low digits
are as good as random. Not every system's clock ticks in single nanoseconds,
though, and on one that does not, the last few digits are always zero. So the
task divides by 1000 first, which leaves microseconds, and takes its digits
from there.

`%` is the remainder operator. `micros % 100` is what is left after dividing by
100, which is always from 0 to 99. Adding 1 moves that to the range 1 to 100.

This is the first task of your own that gives something back. Its first line
says so:

```fk
task secret_number() -> int {
```

`-> int` declares that the task gives back an int, and `give back` is the
statement that does it. `main` calls the task by writing its name with
parentheses and keeps the answer in a pilot.

The listing cannot print the secret, since a different number each run could
not be checked against a fixed expected output. It checks that the number is in
range instead. `and` joins two conditions and is true when both are.

> [!warn]
> A clock is fine for a game and wrong for anything that must not be guessed.
> Do not use this technique for passwords, tokens or keys. For those, write
> `use std::random` and call `random_secure_range(1, 100)`, which draws from
> the operating system's secure generator; see
> [the standard library](stdlib.html#stdcrypto-and-stdrandom).

> [!planned]
> The specification's `std::random` has the shape
> `random::rand_int_range(lo, hi)` and `random::secure()`. V3's module is
> named differently (`random_secure_range`, `random_secure_int`, ...) and has
> no seeded generator.

## Step 4: comparing the guess

Now put a secret and a guess side by side. To keep this step easy to check, the
secret is fixed at 42 for the moment.

{{example:book_guess_compare}}

A word that is not a number counts as `0` for now, which is always too low.
`if` runs its block when its condition is true and moves on otherwise. Chapter 5
covers it properly.

`<` and `>` compare two numbers. An `if` can be followed by any number of
`else if` branches and one final `else`. The conditions are tried from the top,
and the first true one wins. If the guess is neither lower nor higher than the
secret, only one possibility is left, so the last branch needs no condition.

Both `guess` and `secret` are ints. Had you forgotten to convert the guess and
tried to compare the word `text` with `secret`, the compiler would have refused
to build the program. Chapter 3 shows what it says.

## Step 5: guessing until it is right

One guess is not much of a game. The program has to keep asking. That needs a
loop, and a way to stop.

Here is the complete program. Read it once, and then go through the notes
below.

{{example:book_guess}}

### The loop

```fk
    pilot mut solved = false

    repeat until solved {
```

`repeat until` runs its block again and again, and stops when the condition
becomes true. The condition here is a pilot, `solved`, which starts out
`false`. `true` and `false` are values of the type `bool`.

When the player finds the number, the last branch of the comparison sets
`solved = true`. The loop tests the condition before each pass, finds it true,
and stops.

### `mut`

`solved` and `attempts` are declared with `pilot mut`. `mut` says that the
pilot's value will change after it is created. It is a note to the reader: a
plain `pilot` can be changed too, and Chapter 3 shows the form that cannot.
`secret` never changes, so it is a plain `pilot`.

`attempts += 1` is short for `attempts = attempts + 1`.

### `continue` and `break`

Two statements change the course of a loop from inside.

`continue` abandons the rest of the current pass and goes back to the top of
the loop. The program uses it after a guess that is not a number from 1 to
100: `or else 0` turns text that is no number into `0`, which is out of range,
so it asks again. Because `continue` comes before
`attempts += 1`, a mistyped guess is not counted.

`break` leaves the loop at once. The program uses it when the player gives no
guess at all. That happens when the player presses Enter on an empty line, and
also when the input ends, for instance because the program was fed from a file
that ran out. Without this check, a program reading from an exhausted input
would ask forever.

After the loop, `solved` tells the two ways of leaving apart. It is true only
if the player actually found the number.

### A secret you can choose

Look again at `secret_number`:

```fk
task secret_number() -> int {
    pilot micros = time::monotonic_ns() / 1000
    pilot from_clock = micros % 100 + 1

    -- No argument, or one that is no number from 1 to 100: use the clock's.
    pilot argument = process::arg(1) or else ""
    pilot chosen = argument.to_int() or else 0
    if chosen < 1 or chosen > 100 {
        give back from_clock
    }
    give back chosen
}
```

A program can be started with arguments, extra words after its name on the
command line. `process::arg(1)` is the first one; argument 0 is the program's
own name. There may be no first argument, so `or else ""` supplies an empty word.
An empty word is not a number, and neither is `abc`, so in both cases the second
`or else` gives `0`. That is out of range, like a chosen `101`, which no allowed
guess could ever match. For all of them the task gives back the clock's number.

This is not a cheat mode for its own sake. A program whose behaviour depends on
the clock cannot be tested, because you cannot say in advance what it should
print. Giving the secret from outside makes the game repeatable. The listing
above was checked exactly that way: started with the argument `42`, and fed
five lines of input.

## Playing it

To play with a chosen secret, pass it after `--`. Everything after `--` goes
to your program, not to `freak`:

```sh
freak run -- 42
```

To play properly, leave the argument off:

```sh
freak run
```

`freak build` makes a program you can start without `freak`. In this project
it is written next to the source, as `src/main`:

```sh
freak build
./src/main 42
```

Try the edges. Type a word instead of a number. Type a number with spaces
around it. Press Enter on an empty line. The program has an answer for each.

## In V4

This chapter's programs are V4 programs. The game's logic can also be written
without the conversation: the program
plays against itself. It guesses the middle of the range, uses the verdict to
halve the range, and counts its guesses. It gives the count back from `main`,
where it becomes the exit code.

{{v4:guess_logic}}

Seven guesses to find 42: it tries 50, 25, 37, 43, 40, 41 and then 42.

The pilots that change are declared without `mut`, and V4 accepts them. In V4,
as in V3's default mode and in the specification's section on pilots, a pilot
can be reassigned unless it is declared `fixed`. `pilot mut` is accepted too,
as another way of saying the same thing:

{{v4:pilot_mut}}

The book keeps writing `pilot mut` for every pilot that changes. The compiler
does not need it, but it tells the reader which values are going to move.

## Summary

You built a complete interactive program. Along the way you used:

- `pilot` to name a value, and `pilot mut` to say that it will change
- `ask` to read a line, and `say` with `{name}` interpolation to print
- methods on words: `trim()` and `to_int()`, with `check` and `or else` for text that is not a number
- the types `word`, `int` and `bool`, which you wrote down only once, as a task's return type
- `if`, `else if` and `else` to choose
- `repeat until` to loop, with `continue` and `break` to steer
- a task that gives back a value, built-in operations in the `time::` and `process::` namespaces, and command-line arguments to make the program testable

Each of these was introduced quickly. The next three chapters go back over
them with care. [Chapter 3](book-pilots-and-types.html) starts with pilots and
the types of the values they hold.

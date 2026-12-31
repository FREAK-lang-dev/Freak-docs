# Tutorial 1: Your first program

> Build and run a FREAK program from nothing, then grow it into something with a shape and a method. About 15 minutes.

This assumes you have a working `freak` on your PATH. If not, install it with
[The Freak Book, chapter 1](book-getting-started.html) first, or
[build it from source](getting-started.html).

## Step 1 — Say something

Create `greet.fk`:

```fk
task main() -> void {
    say "Valkyries, launch"
}
```

Run it:

```sh
freak run greet.fk
```

Two things are already worth noticing. `say` needs no import — it is a compiler
builtin, always in scope. And `main` is optional: statements written at the top
level of a file run in order, so this would work too:

```fk
say "Valkyries, launch"
```

Use `main` anyway. It gives you somewhere to put local bindings.

## Step 2 — Bindings

`pilot` introduces a binding. Add a couple:

```fk
task main() -> void {
    pilot callsign: word = "Valkyrie-1"
    pilot sorties: int = 12

    say callsign
    say word_from_int(sorties)
}
```

The annotation is optional — `pilot sorties = 12` infers `int`. Note
`word_from_int`: `say` accepts `int` directly, but the moment you want to glue
a number onto a word you must convert it, because `+` will not mix types.

There are five types worth knowing at this stage: `int`, `num` (float), `word`
(string), `bool`, and `void`. Full list in
[Bindings & types](language-basics.html).

> [!warn]
> **Do not name anything `Pilot`.** V3 matches keywords case-insensitively, so
> `Pilot`, `PILOT` and `pilot` are the same token, and none can be an
> identifier. The same trap catches `Result`, `Max`, `Check`, `Route`, `Move`,
> `Copy`, `Some`, `Ok`, `Err` and `Done`. Pick a synonym — this tutorial uses
> `Aviator`.

## Step 3 — Interpolation

Instead of converting and concatenating, put the value in the string:

```fk
task main() -> void {
    pilot callsign: word = "Valkyrie-1"
    pilot sorties: int = 12

    say "{callsign} has flown {sorties} sorties"
}
```

`{path}` substitutes a binding. A *path* is an identifier plus optional
`.field` hops — `callsign`, `unit.name`, `self.frame.thrust`.

Since 0.16.1 the braces also take expressions and calls, such as
`{sorties + 1}` or `{rank_for(sorties)}`. This tutorial works values out into
bindings, which reads better once an expression grows.

## Step 4 — A task of your own

`task` declares a function; `give back` returns from it.

```fk
task rank_for(sorties: int) -> word {
    if sorties >= 50 { give back "veteran" }
    if sorties >= 10 { give back "regular" }
    give back "rookie"
}

task main() -> void {
    say rank_for(12)
}
```

There is **no implicit return**. A block-bodied task that returns a value needs
`give back` on every path — a bare expression at the end is evaluated and
discarded. The arrow shorthand `=> expr` from the specification does not parse
in V3.

Order does not matter: every task is indexed before any body is checked, so
`main` can call a task declared below it.

## Step 5 — A shape

`shape` is V3's record type, and the only user-defined type there is.

```fk
shape Aviator {
    name: word
    sorties: int
}

task main() -> void {
    pilot takeru: Aviator = Aviator { name: "Shirogane Takeru", sorties: 12 }
    say takeru.name
    say word_from_int(takeru.sorties)
}
```

Every field must be supplied by name at construction. Fields are readable and
assignable, and they chain: `unit.frame.thrust`.

## Step 6 — Methods

`impl` attaches tasks to a shape. Whether the first parameter is `self` decides
how you call it.

```fk
impl Aviator {
    -- No self: an associated method, called Aviator::recruit(...)
    task recruit(name: word) -> Aviator {
        give back Aviator { name: name, sorties: 0 }
    }

    -- With self: an instance method, called value.rank()
    task rank(lend self) -> word {
        if self.sorties >= 50 { give back "veteran" }
        give back "rookie"
    }
}
```

Write `self` without a type, never `self: Aviator`: the compiler fills in the
owning shape. `lend` borrows the value for the call. Without it the method takes
the value over, and you could not use `takeru` again afterwards.

## Step 7 — Loops

Three of the loop forms. [Control flow](control-flow.html) has the rest,
including `for each` and `while`:

```fk
repeat 12 times { takeru.sorties += 1 }     -- counted
repeat until done { work() }                 -- condition, tested first
training arc until ready max 8 sessions { }  -- bounded, cannot spin forever
```

Any pilot can be reassigned unless it is declared `fixed`. Writing `pilot mut`
is optional; it tells the reader the value will change.

## The finished program

Everything above, assembled:

{{example:tut_greet}}

## Where to go next

- [Tutorial 2](tutorial-cli-tool.html) — a real command-line tool with files and colour
- [Tutorial 3](tutorial-data.html) — lists, and modelling data properly
- [Control flow](control-flow.html) — the loop and branch forms in detail
- [Not in V3](not-in-v3.html) — what to write instead of the features the specification promises

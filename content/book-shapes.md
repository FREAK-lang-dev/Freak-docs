# Shapes

> Group several values under one name with a type of your own, and learn what happens when you pass it around.

So far every value has been one number, one truth value or one piece of text.
A fighter in a roster is several things at once: a callsign, a model, its fuel,
whether it is ready. A *shape* puts those together and gives the group a type
name. It is what other languages call a struct or a record. This chapter
covers:

- declaring a shape and building a value of it
- reading and changing fields, and shapes inside shapes
- the mistakes the compiler catches
- what a shape value really is: a handle, not a copy
- passing shapes to tasks, in the default mode and under `--strict-borrow`

## Declaring a shape

A shape declaration names the type and lists its *fields*, each a name and a
type:

{{example:book_shapes_declare}}

`shape Fighter { ... }` goes at the top level of the file, beside your tasks.
Each field line is a name, a colon and a type, exactly like a task parameter.
The types can be `int`, `num`, `bool`, `word`, or another shape.

To build a value, write the shape's name and a value for every field in
braces: `Fighter { callsign: "Valkyrie-1", ... }`. A value of a shape is often
called an *instance* of it. Read a field with a dot: `jet.callsign`. Inside a
word, `{jet.callsign}` interpolates it, as Chapter 6 described.

By convention shape names start with a capital letter, and task and pilot
names do not. That keeps `Fighter` the type apart from `jet` the value.

### Every field, in order

The braces must give every field, by name, in the order the shape declares
them. Leave one out and the program does not build:

{{diagnostic:book_shape_missing_field}}

The message counts arguments because the compiler treats a shape value like a
call that takes one argument per field. Giving the fields in a different order
is refused too, even with every name right:

{{diagnostic:book_shape_field_order}}

> [!note]
> The order rule surprises people coming from other languages, where named
> fields can come in any order. V3 checks the names, so you cannot put a value
> in the wrong field by mistake, but it still wants them in declaration order.
> V4 accepts any order, as the end of this chapter shows.

### Naming a shape

A shape name cannot be a keyword, and V3's keywords are reserved in every
letter case, as Chapter 3 explained. So `Pilot`, `Task` and `Shape` are not
available as shape names:

{{diagnostic:book_shape_keyword_name}}

## Fields

A field works like a pilot that lives inside the value. You can assign to it,
use `+=` and the other compound assignments on it, and read it anywhere an
expression goes. A field can itself be a shape, and then the dots chain:

{{example:book_shapes_fields}}

`jet.engine.thrust` reads from left to right: the `engine` field of `jet`,
then the `thrust` field of that engine. Interpolation follows the same paths.

The value spreads over several lines here, which is fine as long as a comma
still separates each field from the next. A new line alone is not enough
between fields when you build a value, although it is when you declare the
shape.

The compiler checks every field name against the declaration:

{{diagnostic:book_shape_no_field}}

`say` prints a word, an int, a num or a bool, and nothing else. A shape has no
built-in way to print itself, so you print its fields:

{{diagnostic:book_say_shape}}

Chapter 8 shows the usual answer: a method on the shape that describes it as a
word.

## A shape value is a handle

Here is the part of shapes that surprises people. A shape value does not hold
its fields directly. It holds a *handle*, a reference to the place where the
fields are stored. Copying the value copies the handle, so both copies point at
the same fields.

{{example:book_shapes_handles}}

Follow it line by line.

- `refuel` receives `lead` and adds 20 to its fuel. Because the task received
  a handle to the same fields, the change is visible to `main` afterwards:
  `lead.fuel` is 60.
- `also_lead = lead` does not make a second fighter. It makes a second name
  for the same one, so setting `also_lead.fuel` to 5 changes `lead.fuel` too.
- `==` on two shapes asks whether they are the same value, not whether their
  fields are equal. `lead == also_lead` is true. `twin` has exactly the same
  field values as `lead`, and `lead == twin` is still false.

This is different from ints, nums, bools and words, which Chapter 4 showed are
copied into a task: changing a parameter there never changes the caller's
value.

> [!warn]
> Sharing is easy to forget. If two names refer to one shape and you change it
> through one of them, the other sees the change. When you want an independent
> copy, build a new value field by field. Chapter 8 turns that into a method.

To compare two shapes by their contents, compare the fields you care about:
`lead.callsign == twin.callsign and lead.fuel == twin.fuel`.

## Shapes under `--strict-borrow`

V3 has a stricter build mode, switched on with `freak build --strict-borrow`.
It is a first version of a borrow checker, which Part III covers, and it adds
one rule: shapes, like words and lists, have a single owner. Passing one to a task
*moves* it into the task, and the caller may not use it afterwards. So the
program above, which reads `lead.fuel` after passing `lead` to `refuel`, does
not build in strict mode:

{{diagnostic:book_shape_moved}}

The message is one of the borrow checker's voices. It means: you gave this
value to someone else, so it is no longer yours to use.

The pattern that works in both modes is to give the shape back. The task takes
the fighter, changes it, and returns it, and the caller stores the result:

{{example:book_shapes_give_back}}

Every shape listing in this book from here on builds both ways unless it says
otherwise. Part III explains ownership and the strict checker in full.

## In V4

V4's shapes are real values laid out in memory, not handles. The fields can be
given in any order, and the rest works as in V3:

{{v4:shapes}}

Because a V4 shape is a value with one owner, assigning it to another pilot
moves it, in every mode. V4's borrow checker, which the specification calls
Meiya, then refuses any later use of the old name:

{{v4:shape_moved}}

That is the V4 counterpart of V3's handle sharing: where V3 quietly gives you
two names for one fighter, V4 makes you choose. Chapter 13 covers Meiya, and
how V4 lends a value without moving it.

## Planned

> [!planned]
> The specification gives fields default values, so a construction can leave
> them out, and lets a shape take type parameters, as in `shape Pair<A, B>`.
> V3 has neither. V4 has generic shapes, which Chapter 35 covers.

> [!planned]
> A shape field cannot hold a `List` in V3: the compiler refuses it with `V3
> owned shape fields do not yet support List values`. Chapter 9 shows the
> usual workaround. V4 lifts the rule.

## Summary

`shape Name { field: type ... }` declares a type of your own. A value is built
with every field named, in declaration order, and fields are read and changed
with dots, through any depth of nesting. `say` cannot print a shape, but
interpolation can print its fields.

In V3 a shape value is a handle: tasks and other pilots that receive it share
the same fields, and `==` compares handles, not contents. Under
`--strict-borrow` a shape has one owner, so a task that changes a shape gives
it back.

[Chapter 8](book-methods.html) attaches tasks to shapes as methods.

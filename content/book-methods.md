# Methods and `impl`

> Attach tasks to a shape, so that a value carries the operations that belong to it.

Chapter 7 built fighters and then wrote tasks beside them that took a fighter
as an argument. That works, but the tasks float free of the type they are
about. An `impl` block puts them with the shape. This chapter covers:

- `impl` blocks, methods and `self`
- associated tasks such as `Fighter::new`, and constructors by convention
- methods that change the value they are called on
- copying a shape with a method
- two shapes with methods of the same name
- `impl Doctrine for Shape`, and what it does and does not do in V3

## Methods

An `impl` block names a shape and holds tasks for it:

{{example:book_methods}}

There are two kinds of task in the block, told apart by their first parameter.

A task whose first parameter is `self` is a *method*. You call it on a value
with a dot, `jet.describe()`, and inside the method `self` is that value. `self`
is written alone, without a type: it is always the shape the `impl` block
names. Any further parameters come after it and are passed in the parentheses,
as `jet.can_fly(150)` passes 150 as `distance`.

A task without `self` is an *associated task*. It belongs to the shape, but
not to any particular value of it, so you call it on the shape's name with two
colons: `Fighter::new("Valkyrie-1")`.

### Constructors

`new` is an associated task that builds a value. FREAK has no special
constructor syntax. By convention, an associated task named `new` gives back a
fresh value with sensible defaults, so that code using the shape does not need
to know every field. Here every fighter starts with 100 fuel. You can have as
many of these as you like, with any names: `Fighter::new`,
`Fighter::training_jet`, `Fighter::from_line`.

### Calling the right way

A method needs a value, and an associated task does not take one. Mixing the
two up is caught. Calling a method on the shape's name, with no value to be
`self`, finds nothing to call:

{{diagnostic:book_method_without_value}}

And calling an associated task on a value does not work either, because `new`
is not a method of fighters:

{{diagnostic:book_associated_on_value}}

A misspelled method gets the same kind of message:

{{diagnostic:book_method_missing}}

## Methods that change `self`

A method can assign to the fields of `self`. Because a shape is a handle, as
Chapter 7 explained, the change lands in the value the method was called on:

{{example:book_methods_change}}

`lead.burn(30)` takes 30 from `lead.fuel`. `lead` is a plain `pilot`, not
`pilot mut`, and that is allowed: `mut` is about giving the pilot a different
fighter, not about changing the fields of the fighter it has. The listing
builds under `--strict-borrow` too.

### Copying with a method

`copy_of` is the usual way to get an independent copy. It builds a new fighter
from the fields of `self`, so the copy and the original share nothing.
`spare.burn(70)` changes the spare and leaves `lead` alone.

This works under `--strict-borrow` where the free-standing tasks of Chapter 7
did not. Calling a method on a value does not move the value into the method,
so `lead` stays usable after `lead.copy_of()`. When a task needs to look at a
shape without taking it, making that task a method is often the simplest fix.

## Methods with the same name

Each shape's methods are its own. Two shapes can both have a `describe`, and
the compiler picks the right one from the type of the value:

{{example:book_methods_same_name}}

Behind the scenes, V3 turns each method into an ordinary task named after the
shape and the method, here `Fighter_describe` and `Carrier_describe`. That is
why the names do not clash. It also means a task of your own called
`Fighter_describe` does:

{{diagnostic:book_method_name_clash}}

## `impl Doctrine for Shape`

The specification has *doctrines*: named sets of methods a type promises to
provide, which other languages call traits or interfaces. `Add` is the
doctrine for `+`. V3 does not have doctrines yet, but it accepts the form of
an `impl` that names one:

{{example:book_methods_doctrine}}

The methods inside are ordinary methods, and `a.add(b)` calls one. What V3
does not do is connect the doctrine to anything. Implementing `Add` does not
make `+` work on your shape:

{{diagnostic:book_operator_not_dispatched}}

V3 also does not check the doctrine. It does not have to exist, its methods do
not have to be the right ones, and any name compiles. A `doctrine` declaration
itself does not parse in V3. Until doctrines arrive, treat `impl Add for Vec2`
as a comment that says which doctrine you mean to implement, and call the
methods by name.

> [!note]
> Writing `impl Add for Vec2` anyway is still worth it. When V4 replaces V3,
> those blocks will start to mean what they say, and `a + b` will work.

## In V4

V4 has methods, associated tasks and constructors as V3 has them. It adds a
choice V3 does not offer: how a method receives `self`. `lend self` borrows
the value to read it, `lend mut self` borrows it to change it, and plain
`self` takes the value over, moving it into the method.

{{v4:methods}}

A method that only reads, like `describe`, takes `lend self`. A method that
changes fields, like `burn`, takes `lend mut self`, and the caller keeps its
fighter afterwards. Chapter 13 explains lending in full.

There is one rough edge. A task with no arrow is `void` in V4, as Chapter 4
showed, but a method with no arrow does not build yet. Write `-> void` on
methods that give nothing back:

{{v4:method_without_type}}

And in V4 doctrines are real. `impl Add for Vec2` makes `+` work:

{{v4:operator_add}}

Chapter 35 covers doctrines, generic tasks and `dyn` dispatch, which V4 already
runs.

## Planned

> [!planned]
> The specification lets a method be declared in a doctrine with a default
> body, and lets a generic task require a doctrine of its type parameter, as in
> `task show<T: Display>(item: T)`. V3 has neither. V4 has both.

## Summary

An `impl Shape { ... }` block holds tasks for a shape. A task whose first
parameter is `self` is a method, called on a value with a dot. A task without
`self` is an associated task, called on the shape's name with `::`, and an
associated `new` is the usual constructor.

Methods can change the fields of `self`, and the change is visible to the
caller. A `copy_of` method gives an independent copy. Method calls do not move
the value, so methods keep shapes usable under `--strict-borrow`. Shapes can
share method names. `impl Doctrine for Shape` compiles in V3 but connects to
nothing: call the methods by name.

[Chapter 9](book-lists.html) collects values into lists.

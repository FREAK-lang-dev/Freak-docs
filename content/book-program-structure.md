# Program structure

> Know which names a program can see, how the standard library gets in, and how to split a program across several files.

Every program so far has been one file. That works for a long time, but at
some point a program wants to be several files, each about one thing. This
chapter covers:

- the single namespace of a one-file program
- how the standard library reaches your program, and what `use std::` does
- naming conventions that keep a flat namespace tidy
- projects: a `hangar.toml`, modules, and `use self::`
- what a module can share, and the mistakes the compiler catches

## One file, one namespace

In a program built from one file, every task and shape at the top level of the
file shares one *namespace*, one set of names. The standard library is in it
too, once a `use` line names the tasks you want:

{{example:book_structure_namespace}}

`string_pad_right` and `string_reverse` come from `std/string.fk`, which the
compiler carries with it. With `--v3.5` they are reachable without the `use`
line. `roster_line` and `roster_total` are this file's
own. Nothing in the call tells them apart, and nothing has to.

Because there is one namespace, a name can mean only one thing. Two tasks of
your own with the same name do not build, even with different parameters:

{{diagnostic:book_task_name_twice}}

FREAK has no *overloading*, choosing between tasks of one name by their
argument types. Give each task its own name: `describe_fuel` and
`describe_callsign`.

The compiler's *builtins*, such as `say`, `word_from_int`, `parse_status` and
the `fs::` calls, are reserved in the same way. A task of yours cannot take
one of their names:

{{diagnostic:book_builtin_name_clash}}

### A standard library task can be replaced

The standard library's tasks are different. They are ordinary FREAK code, and
a task of yours with the same name takes the place of the library's, without a
word from the compiler:

{{example:book_structure_std_replaced}}

The call reaches your `string_reverse`, not the library's. That can be useful
on purpose, but it is easy to do by accident, since the library has hundreds
of tasks. The [standard library reference](stdlib.html) lists them, and the
next section shows the naming habit that avoids collisions.

## Names with prefixes

Look at the standard library's names: `string_reverse`, `string_pad_right`,
`list_sort_int`, `json_parse`, `math3d_cross`. Each starts with the name of the
file it comes from. In a flat namespace, the prefix does the job a module
name does in other languages. It says where a task lives, and it keeps
`json_parse` and a future `toml_parse` from colliding.

Do the same in a one-file program once it grows past a screen or two. Group
the tasks about the roster as `roster_line`, `roster_total`, `roster_find`, as
the listing above does, and the tasks about fuel as `fuel_burn` and
`fuel_low`. The convention is also the first step towards splitting the file:
each prefix is a module waiting to happen.

Shapes have their own way to group names. A method is called on a value, and
two shapes can both have a `describe`, as Chapter 8 showed.

## How the standard library gets in

The standard library is a folder of `.fk` files that ships beside the
compiler, with a manifest, `std/std.toml`, that lists them. Each module in the
manifest has a *load mode*:

| Mode | Linked into |
|---|---|
| `always` | every build: `math`, `string`, `convert`, `algorithm`, `json`, `version` |
| `llvm` | every build with the default LLVM backend: `runtime`, `http` |
| `use` | only programs that ask for it with a `use std::` line |

The `use` modules are the larger, more specialised ones: `math3d`, `zip`,
`test`, `json_document`, `ui`, `http_server`, `random`, `crypto` and `tls`.
Asking for one is a line at the top of the file:

{{example:book_structure_use_std}}

`use std::math3d` links `std/math3d.fk` into the build, and its tasks and
shapes join the namespace, prefixed with `math3d_` like the rest. `math3d_vec3`
builds a vector, `math3d_cross` gives the vector at right angles to two others,
and `math3d_dot3` multiplies two vectors into one number. Without the
line they are not there:

{{diagnostic:book_std_without_use}}

A `use std::` line does not import names one by one. It switches the whole
module on, and its names arrive in the one namespace with everything else. The
module has to be one the manifest lists:

{{diagnostic:book_std_unknown_module}}

## Projects

A program of several files is a *project*: a folder with a `hangar.toml`
manifest at the top, which names the files. `freak init NAME` makes one, with
a `hangar.toml`, a `src/` folder and a test. Here is a small one, by hand:

{{example:book_structure_project}}

The `[project]` table gives the project a name and a version, says it is an
`app`, a program to run, rather than a `lib`, a library for other projects,
and names its `entry`, the file that holds `main`. The `[modules]` table lists
the project's other files, each under a *module name*. `roster` is the module
in `src/roster.fk`.

To build it, run `freak build` or `freak run` inside the folder, with no file
name. The compiler reads the manifest, and the binary lands beside the entry
file, here `src/main`.

### `use self::`

Inside a project, each file has its own namespace. `src/main.fk` cannot see
the tasks of `src/roster.fk` until it imports them:

```fk
use self::roster::{squadron_size, callsign_for}
```

`self` means this project, `roster` is the module name from the manifest, and
the braces list the names to bring in. Leave the line out, and `callsign_for`
is unknown in `main.fk`:

{{diagnostic:book_module_not_imported}}

The braces are required. There is no `*` that brings in a whole module:

{{diagnostic:book_import_glob}}

Naming each import is more typing, but it means every name in a file is either
declared there or listed at the top. You never have to search the project to
find where a task comes from.

### Modules have their own names

Because each module has its own namespace, the prefixes of a one-file program
are no longer needed. Two modules can both have a `describe`, and a file that
wants both renames one as it imports it, with `as`:

{{example:book_structure_modules}}

This project shows the rest of what modules can do.

- **Shapes cross modules.** `fuel` declares `Tank` and its methods. `main.fk`
  imports `Tank` to build one with `Tank { amount: 15 }`, and calls the
  `describe` method on it. The value from `full_tank()` has its methods
  whether or not the shape's name is imported. The name is only needed to
  write the shape's type or build a value of it.
- **Modules import from each other.** `radio` imports `low` from `fuel`, with
  the same `use self::` line a main file uses.
- **`as` renames an import.** `describe as radio_line` brings in radio's
  `describe` under a new name, so that `main.fk` can keep its own `describe`.

An import may not take a name the file already declares:

{{diagnostic:book_import_name_clash}}

Rename the import with `as`, or rename your own task.

A `use self::` line only works inside a project. In a file built on its own
there are no modules to import from:

{{diagnostic:book_self_outside_project}}

> [!note]
> The standard library is not split up by modules. Its tasks are visible in
> every file of a project, and a `use std::math3d` line in any one file
> switches `math3d` on for all of them.

### Other projects

A project can also use another project, a library, as a *dependency*. The
library lists what it offers under `[exports]` in its manifest, and the
project that uses it names it under `[dependencies]` and imports through that
name, as in `use greeter::{greet}`. The [Hangar page](hangar.html) covers the
manifest in full, and Chapter 23 will cover Hangar and packages.

## In V4

Inside a project marked `edition = "alternative-4"`, `freak build` uses V4, as
long as every package the project uses is marked the same way. Otherwise it
builds with V3.5 and prints a one-line note saying why. V4 reads the same `hangar.toml` and builds its
modules and packages. Within one file, every task is visible everywhere, as in
V3.

Between files there is a difference. A module's tasks are private in V4 unless
they are marked `launch`, so a project written for V3 needs that word on every
task another file imports. It is accepted in a single file too:

{{v4:structure_launch}}

## Planned

> [!planned]
> The specification makes each file a module whose declarations are private
> unless marked `launch`, with `launch(package)` for names shared only inside a
> project, glob imports with `use module::*`, and re-exports with `launch use`.
> V3 has projects and `use` with named imports, but everything in a module is
> visible to any file that imports it, and `launch` and `*` do not parse. V4
> has private modules and `launch`.

## Summary

A one-file program has one namespace, shared with the standard library's
tasks. Two tasks cannot share a name, and a task cannot take a builtin's name,
but a task of yours silently replaces a standard library task of the same
name. Prefixes such as `roster_` keep a flat namespace tidy.

The standard library is listed in `std/std.toml`. Most of it is linked into
every build. `use std::math3d` and the other `use` lines switch on the larger
modules, whole.

A project is a folder with a `hangar.toml` that names an entry file and the
other files as modules. `freak build` inside the folder builds it. Each file has
its own namespace, and `use self::module::{name, other as alias}` imports what
it needs. Shapes and their methods cross modules, and modules can import from
each other. There is no `*` import.

Part II continues with the chapters still to be written: [the book's
contents](book.html) lists them.

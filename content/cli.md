# Compiler CLI

> Every subcommand and flag the shipping V3 `freak` binary actually recognises.

```sh
freak <command> [file.fk] [options]
```

Plain `freak` shows the logo and where to start. `freak help` lists every
command and flag.

## Commands

| Command | What it does |
|---|---|
| `freak build <file.fk>` | Compile to a native binary beside the source |
| `freak run <file.fk>` | Build, then execute |
| `freak check <file.fk>` | Lex, parse and type-check only for errors, without building. Add `--v4` for V4 |
| `freak transpile <file.fk>` | Emit `.c` or `.ll` and stop |
| `freak init NAME [--template=cli\|lib\|http]` | Create a project: manifest, sources and a test |
| `freak doctor` | Validate the toolchain and payload |
| `freak upgrade` | Download and stage a newer FREAK |
| `freak build\|run\|check\|test --v4` | The same command with the bundled V4 compiler; see [below](#the-bundled-v4-preview) |
| `freak v4 check\|emit\|build FILE.fk [--output=ABS]` | Run the bundled V4 preview compiler (since 0.16.0); see [below](#the-bundled-v4-preview) |
| `freak bootstrap-v4 --source=DIR --output=NEW_DIR` | Build a V4 preview yourself from a source checkout |
| `hangar <cmd>` | Package manager, its own command; see [below](#hangar) |
| `freak version`, `freak --version`, `freak -V` | Print the version. `--verbose` adds the compiler, runtime and library versions that have to match |
| `freak help`, `freak --help`, `freak -h` | List every command and flag |
| `freak about [--pioneers]` | What FREAK is, and its history |
| `freak doc <file.fk> [-o DIR] [--test]` | HTML docs from `---` and `--!` comments, read by the V4 front end. `--test` builds and runs the examples in them |
| `freak lsp` | Language server for editors, over stdio |
| `freak flex` | Play every scene the CLI has |
| `freak test` | In a project: build and run the tests listed in `hangar.toml` |
| `freak audit-science` | List every `for science,` call site |
| `freak audit-trust` | List every `trust me` block with its honor level |
| `freak audit-miracles` | List every `deus_ex_machina` block |
| `freak foreshadow-audit` | Report unpaid `foreshadow` bindings |
| `freak audit-conformance` | Verify the implementation status table against the code |

> [!note]
> `freak check` loads the standard library and follows `use` lines like
> `freak build`, so a file that passes one type-checks in the other. Older
> releases compiled the file alone and reported `unknown callable` for anything
> from `std/`.

> [!note]
> The audit subcommands shell out to `python -m freakc`. They need the Python
> bootstrap package and the repository's audit inputs; the native V3 binary
> does not contain that auditor.

## Options

| Flag | Effect |
|---|---|
| `--llvm` | LLVM backend. **Default.** Full language surface. Since 0.16.0 it builds in process through LLVM's IRBuilder |
| `--llvm-text` | LLVM through textual IR handed to Clang, the 0.15 path. Same as `FREAK_IRBUILDER=off` |
| `--c` | Portable C backend. No claimed executable shape storage |
| `--O0` … `--O3` | Optimisation level. Default `--O2`. The older `--opt=N` still works |
| `--flto`, `--tlto` | Full or thin LTO. The older `--lto[=thin\|full\|off]` still works |
| `--diagnostic-cast=MODE` | `off` (default), `minimal` or `normal`. Adds a character's comment after each diagnostic; the diagnostic and exit status are unchanged |
| `--target=TRIPLE` | Cross-compile target triple, or a short name: `linux-x64`, `linux-arm64`, `windows-x64`, `macos-arm64` |
| `--full-stdlib` | Emit all of the standard library. By default a build leaves out what the program never uses |
| `--motion=1000\|full\|reduced\|off` | How much the CLI animates in a terminal. `--reduced-motion` and `--no-animation` are short forms. Pipes and CI always get plain output |
| `--waifu` | Captain Tomoshi reacts to your builds. Off by default |
| `--strict-borrow` | Enable the opt-in Phase-1 ownership checker |
| `-o NAME`, `--output=NAME` | Name of the output binary. Default: the source basename |
| `--lib-dir=DIR`, `--link=NAME` | Extra library folders and libraries for [native C libraries](ffi.html). Both repeat |
| `--timings`, `--timings=json` | Print a per-phase millisecond table after the build (also on `test`, `hangar` and `bootstrap-v4`). `FREAK_TIMINGS=1` or `json` does the same |

Flags may appear in any order after the file:

```sh
freak run game.fk --c --O3
freak build game.fk --O3 --flto
freak build game.fk --target=x86_64-linux-gnu
freak build game.fk --strict-borrow
```

> [!note]
> `-O` and LTO flags apply to `build` and `run` only. Both commands keep
> verified runtime objects in a per-user cache and reuse them on later builds.
> An entry is reused only when the compiler, runtime sources, target,
> optimisation level and LTO setting all match; otherwise the runtime is
> compiled again. Your own code is still compiled fresh every time.
> Since 0.16.2 the install ships the runtime already compiled, so a first build
> no longer waits for it.

> [!v4]
> `--voice=`, `--clearance=` and `--build-mode=` are V4-only. The output name
> can be chosen with `-o NAME` or `--output=NAME`; without it, it is the source
> basename plus `.exe` (Windows) or no extension elsewhere.

### Build output and timings

Since 0.16.0 a build in a terminal shows live phase rows (sources, lexing,
parsing, type checking, emit, link) with a millisecond timer each, and ends
with a summary card. Every build-shaped command reports how long it took. When
output goes to a pipe or a CI log, the plain line-by-line output is used
instead. `--timings` adds the full phase table, and `--timings=json` prints the
same data as JSON for tools.

### The IRBuilder backend

From 0.16.0 the default LLVM backend builds each module in process with LLVM
22.1.8's own IRBuilder, optimises it there and writes an object file directly.
Clang only links. You
normally have nothing to change; these knobs exist for the rare case:

- `--llvm-text`, or `FREAK_IRBUILDER=off` for a whole shell, uses the old
  textual path. `--lto=thin|full` builds always use it.
- `FREAK_IRBUILDER_TRACE=1` prints which path a build took.
- If the IRBuilder stumbles on a module, the build prints one dim line and
  carries on from the textual IR.
- `freak doctor` reports `LLVM backend: in-process IRBuilder, LLVM 22.1.8`.
  On Windows, `freak.exe` needs `runtime/LLVM-C.dll` from the install for
  this path and falls back to textual IR without it.

## `--strict-borrow`

In V3.5, `--strict-borrow` enables the Phase-1 move checker.
It applies to the C and LLVM backends. You can try it without producing
a binary: `freak check app.fk --strict-borrow`.

| Rule | V3.5 default | V3.5 with `--strict-borrow` |
|---|---|---|
| Use either name after copying an `int`, `num` or `bool` | Allowed | Allowed |
| Reuse a `word`, `List<T>` or shape after moving it to another binding or passing it by value to a task | Not rejected by the move checker | Rejected at compile time |
| Reassign a `fixed pilot`, write its list element or shape field, or call a list mutator through it | Rejected | Rejected |

A plain `pilot` remains reassignable in both modes. A fixed binding prevents
the direct mutations shown here; it does not establish deep immutability.
The flag is not an allocator or leak detector, and a passing build is not
a guarantee about reclamation or the lifetime of manually managed resources.
Follow each runtime API's ownership and release rules, especially at the
[native FFI boundary](ffi.html).

[Tasks in the Freak Book](book-tasks.html) shows an ordinary word argument
that moves and a separate V4 preview example that lends instead. The bundled
V4 preview checks ownership without this switch; do not pass it to
`freak v4`.

## Backends compared

| | LLVM (`--llvm`) | C (`--c`) |
|---|---|---|
| Scalars, control flow, words | yes | yes |
| Arrays and native calls | yes | yes |
| `shape` construction, fields, methods | yes | **not a claimed executable path** |
| Dotted `{shape.field}` interpolation | yes | not claimed |
| `std::ui` windows | Windows only, Win32/GDI | no |
| `std::http` | yes | not linked |
| Debug info | LineTablesOnly DWARF | via Clang |

The rule of thumb: if your program declares a `shape`, build it with the
default LLVM backend.

## Hangar

`hangar` is the package manager. It is its own command, installed next to
`freak`. `freak hangar` still works and prints a note asking for the short form.

| Subcommand | Status |
|---|---|
| `hangar init [name]` | works |
| `hangar add <name> [constraint]` | works: resolves against the registry and pins the version in `hangar.lock` |
| `hangar add <name> --path <dir>` | works |
| `hangar add <name> <repo> [version]` | works |
| `hangar remove <name>` | works |
| `hangar install` | works |
| `hangar install freak` | works |
| `hangar update [package]` | works |
| `hangar outdated` | works |
| `hangar version [patch\|minor\|major]` | works |
| `hangar audit [--fix]` | works |
| `hangar auth login`, `hangar auth status`, `hangar auth logout` | works (`hangar login` / `hangar logout` are shortcuts) |
| `hangar publish [--dry-run]` | works |
| `hangar search <words>` | works: finds packages by name or description |
| `hangar tree` | works: draws the locked dependency graph |

> [!note]
> Since 0.16.0 Hangar only requires that you own the project folder. Projects
> on a second Windows drive (`D:\Projects\app`, which inherits "Authenticated
> Users: Modify") and folders created under `umask 002` used to be refused with
> `package transaction original lock parking failed`; they work now. Hangar's
> private state under `.freak` keeps the strict ownership rules.

What `hangar init` writes:

```toml
project.entry = "src/main.fk"
project.kind = "app"
project.name = "demo"
project.version = "0.1.0"
```

Dependency constraints are matched by `std/version.fk`, whose semver
comparison and `^`-constraint logic you can call directly — see
[Standard library](stdlib.html#stdversion).

> [!note]
> As of 0.15, `freak build`, `freak run` and `freak test` read `hangar.toml`. A
> project's modules and its declared dependencies are compiled in, and
> `use name::{item}` imports an exported task. A project needs `kind` and, for
> an app, `entry`, which both `freak init` and `hangar init` write. See
> [Hangar & packages](hangar.html).

## The bundled V4 preview

Since 0.16.0 every release archive carries a prebuilt V4 preview compiler under
`v4/`, and the installers put it at `<install root>/v4/`. Add `--v4` to a
command to use it:

```sh
freak build app.fk --v4
freak run app.fk --v4
freak check app.fk --v4
freak build app.fk --v4 -g      # line tables for gdb and lldb
```

In a project, leave the file name out. Since 0.16.2 `freak build --v4` also
builds projects with Git and registry packages, with the same `hangar.lock` as
`freak build`. The
[migration guide](https://github.com/FREAK-lang-dev/Freak-lang/blob/main/docs/v4-migration.md)
lists what changes for a V3.5 program.

`freak v4` calls the compiler itself. It forwards its arguments and returns the
exit status:

```sh
freak v4 --version
freak v4 check /abs/path/app.fk
freak v4 build /abs/path/app.fk --output=/abs/path/app
```

It is a preview, not the supported compiler. With `freak v4`, paths must be
absolute. The output folder must be owned by you and not writable by other
users (so `/tmp` itself is refused), and Clang 15 or newer is needed. Without
`--v4`, `freak build` stays the V3 compiler this site documents.

> [!warn]
> On Windows, V4 in 0.16.2 needs the LLVM-MinGW Clang (what the installer sets
> up when Clang is missing), not the one from Visual Studio, and it refuses to
> write to folders on a second drive such as `D:`. Build under your user folder
> on `C:`.

## Environment

| Variable | Meaning |
|---|---|
| `FREAK_HOME` | Authoritative payload root. Overrides checkout-relative and executable-adjacent discovery |
| `FREAK_IRBUILDER` | `off` forces the textual LLVM path (same as `--llvm-text`) |
| `FREAK_IRBUILDER_TRACE` | `1` prints which LLVM path each build took |
| `FREAK_MOTION` | `1000`, `full`, `reduced` or `off`: the default for `--motion` |
| `FREAK_PLAIN` | `1` turns the live build view off |
| `FREAK_LOGO` | A number pins one of the logos plain `freak` picks from |
| `FREAK_WAIFU` | `1`: same as `--waifu` |
| `FREAK_RUNTIME_BUNDLE` | `off` compiles the runtime from source instead of linking the shipped one, for source lines inside it in a debugger |
| `FREAK_TIMINGS` | `1` or `json`: same as `--timings` / `--timings=json` |
| `FREAK_STD` | `bundled` ignores any selected [std bundle](hangar.html#standard-library-bundles) and uses the std shipped with the compiler |

Discovery order for `runtime/` and `std/`:

1. `$FREAK_HOME`
2. the repository root, if the executable sits inside a checkout
3. the directory beside the executable
4. the default installed home

Both `runtime/freak_abi` and `std/freak_abi` must carry the marker the compiler
expects, or the build stops before parsing.

## Generated files

`freak build hello.fk` leaves behind:

```text
hello.fk        your source
hello.obj.ib.o  your program's object file
hello.exe       the binary (`hello` on Linux and macOS)
hello.pdb       debug info, Windows
```

With `--c` it writes `hello.fk.c` instead of the object file, and with
`--llvm-text` the LLVM IR in `hello.fk.ll`.

`freak run` also writes `hello.freak-run-cache`, the proof that `hello` is the
binary it built from exactly these inputs. `freak transpile` produces only the
`.ll` or `.c`.

## Two builds at once

Both backends write the same binary name. `freak run hello.fk` and
`freak run hello.fk --c` therefore write the same `hello` (and the same
`hello.freak-run-cache`). If you start them at the same time, each one can
replace the other's binary before it launches. `freak run` checks the binary
again just before starting it and refuses one it did not just verify, so most
collisions end in a `RUN ABORTED` message. The check cannot cover the last
instant between it and the launch, so a replacement that lands exactly then can
still start the other build's program. Separate outputs avoid the race.

To build side by side, give each build its own output:

```sh
freak run hello.fk -o hello-llvm
freak run hello.fk --c -o hello-c
```

Separate directories work too. CI jobs that build the same source in parallel
should do one of these.

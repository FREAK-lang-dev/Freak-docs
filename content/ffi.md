# extern & FFI

> Since 0.16.0 V3 calls functions in C shared libraries through `extern [C] { }` blocks. The older one-line `extern task` still works for symbols the program already links. To call FREAK from C# or C, see [Shared libraries](shared-libraries.html).

## C library blocks

```fk
use std::ffi

extern [C, link="greet"] {
    task greet_add(a: c_int, b: c_int) -> c_int
    task greet_hello() -> *const c_char

    @link_name("greet_add")
    task plus(a: c_int, b: c_int) -> c_int
}
```

A block declares any number of tasks from one library, on both backends.
Signatures use the [C boundary types](#types-at-the-boundary).
`@link_name("sym")` binds a FREAK name to a different C symbol. The C library
is always linked, so a block without `link=` reaches libc directly:

{{example:ffi_blocks}}

### Link at build time: `link=`

- `link="greet"` becomes `-lgreet`. A value with a path separator or a library
  suffix (`link="./vendor/libgreet.so"`) is used as a file, relative to the
  source file.
- The source file's folder is always searched. `--lib-dir=DIR` adds folders
  and `--link=NAME` adds libraries; both repeat.
- On Linux and macOS the binary gets an rpath for its own folder and every
  `--lib-dir`, so a library next to the executable is found at run time. A
  macOS dylib should use an `@rpath/...` install name.
- On Windows the linker needs the import library (`greet.lib` or
  `libgreet.dll.a`), and the DLL must sit next to the `.exe` or on `PATH` at
  run time. With only the DLL, use `load=`.
- `freak run` fingerprints every library a build can link and rebuilds when
  one changes.

### Load at run time: `load=`

```fk
extern [C, load="greet"] {
    task greet_add(a: c_int, b: c_int) -> c_int
}
```

Nothing is linked. Each task is resolved on its first call (`dlopen` /
`LoadLibrary`), next to the executable first and then on the platform's search
path. A bare name becomes `libgreet.so`, `libgreet.dylib` or `greet.dll`. A
missing library or symbol stops the program with a message that names it.

### Platform-specific blocks

```fk
extern [system, link="user32", if target_os = "windows"] {
    task MessageBeep(kind: c_uint) -> c_int
}
extern [C, link="m", if target_os = "linux"] {
    @link_name("cbrt")
    task cube_root(x: c_double) -> c_double
}
```

A block whose condition doesn't match the build target, including a
`--target=` cross build, is skipped. `target_arch = "x86_64"` / `"aarch64"`
works the same way.

## Types at the boundary

The `std::ffi` aliases are declared at their real C width and behave as
ordinary values inside FREAK:

| In the signature | C type | In FREAK |
|---|---|---|
| `c_int`, `c_uint`, `c_short`, `c_ushort`, `c_char`, `c_uchar` | `int`, `unsigned`, `short`, ... | `int` |
| `c_long`, `c_ulong` | `long` (32-bit on Windows) | `int` |
| `usize`, `c_size`, `isize`, `c_isize` | `size_t`, `ptrdiff_t` | `int` |
| `c_double`, `c_float` | `double`, `float` | `num` |
| `c_bool` | `_Bool` | `bool` |
| `*T`, `*const T`, `*mut T` | any pointer | `int` (an address) |
| `-> void` / `-> c_void` / no arrow | `void` | — |

Inside a block, FREAK's own `int`, `num`, `bool` and `word`, and `List`, are
rejected by name: they make no promise about C's layout. A `word` is not a
`char*`, so convert explicitly with the helpers below.

## std::ffi helpers

| Helper | What it does |
|---|---|
| `ffi::cstring(w) -> int` | Copy a word into new C memory (free it with `ffi::free`) |
| `ffi::from_cstring(p) -> word` | Copy a NUL-terminated C string; null reads as `""` |
| `ffi::alloc(size) -> int` / `ffi::free(p)` | Zeroed C memory |
| `ffi::read_i8/u8/i16/u16/i32/u32/i64/f32/f64(p)` | Read a value at an address |
| `ffi::write_i8/.../f64(p, value)` | Write a value at an address |
| `ffi::open(name) -> int` | Load a library (0 on failure) |
| `ffi::symbol(lib, name) -> int` | Address of a symbol (0 if missing) |
| `ffi::close(lib)` / `ffi::last_error() -> word` | Unload, and explain the last failure |

Pointers are plain integers, so pointer arithmetic is addition:
`ffi::read_i32(array + 4 * i)`.

## The one-line form

```fk
extern task name(param: type, param: type) -> returntype
```

The form V3 had before 0.16.0, and still accepts: one task, no block, no
attributes, FREAK types instead of the C aliases. It suits symbols the program
already links (libc, the FREAK runtime). Keep it to `int`, `num`, `bool` and
`void`.

{{example:extern}}

> [!warn]
> **`word` is not `char*`.** In a one-line `extern task`, a `word` crosses as
> the runtime's handle, not a pointer to bytes, so
> `extern task puts(s: word) -> int` compiles and then passes C the wrong
> thing. Use a block with `*const c_char` and `ffi::cstring` instead.

## The reserved symbol namespace

V3 mangles source task symbols into a reserved `__freak_` namespace so
generated code can never be shadowed by user names. Two rules follow:

- An `extern task` whose native name begins with `__freak_` is a **hard type
  error**. This stops a raw ABI symbol from being captured by generated locals,
  parameters, globals or task symbols.
- A source task cannot redeclare a compiler builtin call name. Declaring
  `task say(...)` or `extern task fs::read(...)` is rejected before either
  backend emits code.

## Backend differences

The C backend emits a plain C call and relies on the symbol being declared by
an included header or implicitly. The LLVM backend emits a `declare` for the
symbol with the mapped signature. A signature that disagrees with the real C
function is undefined behaviour on both — there is no cross-check.

## What V3 still lacks

From the bible's §16 these arrive with V4:

| Feature | Status |
|---|---|
| Variadic functions (`printf`, `args: ...`) | V4 |
| Callbacks into FREAK, `@extern_callback("C")`, `@allow_unwinder` | V4 |
| `@layout(C)` shapes passed by value, `@layout(transparent)`, `@repr(u32)` | V4 |
| Calling conventions other than the platform C one (`system` is accepted for Win32) | V4 |
| `*ptr`, `.read()`, `.offset()`, `.cast<U>()` on pointers | V4 — use the `ffi::` helpers |
| `trust me "..." on my honor as .level { }` gating | V4 — does not parse |
| `size_of<T>()`, `align_of<T>()` | V4 |
| `std::os::windows` / `macos` / `linux`, conditional `use[...]` imports | V4 |
| Extern declarations inside Hangar package modules | V4 |
| Checked narrowing of out-of-range integers | V4 — out-of-range values are not checked yet |

There is no `trust me` block in V3, so there is no unsafe boundary to gate and
no honour-level audit trail. `freak audit-trust` scans source text for `trust
me` blocks that the compiler itself would reject.

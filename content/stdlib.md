# Standard library

> Every callable V3 recognises: the compiler builtins, and the FREAK-source modules linked into your build.

There are two distinct surfaces, and the difference matters.

**Compiler builtins** are known to the type checker itself. They always exist,
need no import, and work under `freak check`.

**Standard-library tasks** live in `std/*.fk` as ordinary FREAK source. The CLI
concatenates those files ahead of yours during `freak build` and `freak run`.
They are global tasks in the same flat namespace as your own.

`freak check` loads them too, so it type-checks code that uses the standard
library.

## How modules are loaded

For the optional modules below, a `use std::…` line is a **textual trigger**
telling the build to link the file. Naming a standard module that does not
exist is an error: `unsupported standard module`.

| Module | Loaded |
|---|---|
| `std/math.fk`, `std/string.fk`, `std/convert.fk`, `std/algorithm.fk`, `std/json.fk`, `std/version.fk` | Always |
| `std/runtime.fk`, `std/http.fk` | Always, LLVM backend only |
| `std/math3d.fk` | Only if the source text contains `use std::math3d` |
| `std/zip.fk` | Only if the source text contains `use std::zip` |
| `std/ui/window.fk` | Only if the source text contains `use std::ui` |
| `std/test.fk` | Only if the source text contains `use std::test` |
| `std/json_document.fk` | Only if the source text contains `use std::json_document` |
| `std/http_server.fk` | Only if the source text contains `use std::http_server` |
| `std/random.fk` | Only if the source text contains `use std::random` |
| `std/crypto.fk` | Only if the source text contains `use std::crypto` |
| `std/tls.fk` | Only if the source text contains `use std::tls` |

Since 0.16.0 this table lives in the `[modules]` section of `std/std.toml`,
and a newer signed std can replace the bundled one without a compiler release.
See [standard library bundles](hangar.html#standard-library-bundles).

So `use std::ui` is not an import — it is a build flag written in import
syntax. Everything else is already in scope without it.

## Prelude builtins

| Call | Signature | Notes |
|---|---|---|
| `say(value)` | scalar `-> void` | Prints with a newline. Accepts `int`, `num`, `word`, `bool` — **not** a shape |
| `ask(prompt)` | `word -> word` | Reads a line from stdin |
| `say_err(text)` | `word -> void` | A line on stderr. Call form only. Since 0.16.1 |
| `io::write(text)` / `io::write_err(text)` | `word -> void` | No newline, to stdout or stderr. Since 0.16.1 |
| `chr(code)` | `int -> word` | One character. Since 0.16.1 |
| `panic(message)` | `word -> void` | Aborts the process |

`say` takes a statement form as well as a call form — `say "x"` and
`say("x")` are identical, because `("x")` is just a parenthesised expression.

## Conversion builtins

| Call | Signature |
|---|---|
| `word_from_int(i)` | `int -> word` |
| `word_from_bool(b)` | `bool -> word` |
| `word_to_int(w)` | `word -> int` |
| `word_concat(a, b)` | `word, word -> word` |
| `word_join(handle)` | `int -> word` |
| `char_to_word(code)` | `int -> word` |
| `format_num(f)` | `num -> word` |
| `parse_num(w)` | `word -> num` |
| `parse_status()` | `-> int` — non-zero if the last checked parse failed |
| `parse_clear_status()` | `-> void` |

## `word` methods

Covered in full in [Words & interpolation](words.html#methods):
`.length()`, `.trim()`, `.to_upper()`, `.to_lower()`, `.contains()`,
`.starts_with()`, `.ends_with()`, `.replace()`, `.substring()`, `.char_at()`,
`.to_int()`, `.to_num()`, `.parse_int()`, `.parse_num()`, `.checksum()`,
`.repeated(n)`, `.split(sep)` (since 0.16.0, gives a `List<word>`), plus seven internal
`snapshot_*` helpers.

Scalar methods: `int.to_num()`, `int.to_word()`, `num.to_int()`,
`num.to_word()`, `bool.to_word()`.

## Lists and arrays

Typed `List<T>`: `List::new()`, `List::with_capacity(n)`,
`List::filled(v, n)`, indexing, `.length()`, `.push()`, `.pop()`,
`.capacity()`, `.reserve(n)`, `.clear()`, and since 0.16.0 `.contains(x)`,
`.join(sep)` and content comparison with `==`.

Legacy handle: `array_new`, `array_push`, `array_get`, `array_set`,
`array_len`, `array_release`, `word_join`.

Both, and when each applies — see [Lists & arrays](arrays.html).

## WordBuilder

`word_builder::new`, `with_capacity`, `reserve`, `append`, `append_char`,
`append_int`, `length`, `capacity`, `clear`, `finish`, `discard` — see
[Words & interpolation](words.html#building-words-incrementally).

## ByteBuffer

The only builtin type with real method syntax. Constructed with
`ByteBuffer::new()` or `ByteBuffer::with_capacity(n)`.

{{example:bytebuffer}}

| Method | Signature | Notes |
|---|---|---|
| `.length()` | `-> int` | Bytes written |
| `.capacity()` | `-> int` | |
| `.position()` | `-> int` | The read/seek cursor |
| `.remaining()` | `-> int` | Bytes from the cursor to the end |
| `.reserve(n)` | `int -> void` | |
| `.seek(pos)` | `int -> void` | Move the read cursor |
| `.clear()` | `-> void` | |
| `.truncate(n)` | `int -> void` | |
| `.write_byte(b)` | `int -> void` | |
| `.write_int(n)` | `int -> void` | |
| `.write_int_be(n)` | `int -> void` | Big-endian |
| `.write_word(w)` | `word -> void` | |
| `.read_byte()` | `-> int` | |
| `.read_int()` | `-> int` | |
| `.read_int_be()` | `-> int` | |
| `.read_word(len)` | `int -> word` | |
| `.slice(from, len)` | `int, int -> ByteBuffer` | |
| `.to_word()` | `-> word` | |
| `.status()` | `-> int` | Last failure code; `0` is clean |
| `.clear_status()` | `-> void` | |
| `.release()` | `-> void` | Free the buffer |

> [!note]
> Writes append to the end; `position()` is the **read** cursor, so it stays at
> `0` until you read or `seek`. Errors are reported out-of-band through
> `status()` rather than by return value, since V3 has no `result<T, E>`.

This is the closest thing V3 has to the bible's `std::bytes` §7.14.

## `math::` builtins

Floating point, over `num`.

{{example:stdlib_math}}

| Call | Signature |
|---|---|
| `math::sqrt(x)` | `num -> num` |
| `math::pow(base, exp)` | `num, num -> num` |
| `math::sin(x)` / `math::cos(x)` / `math::tan(x)` | `num -> num` |
| `math::floor(x)` / `math::ceil(x)` | `num -> num` |

That is the entire `math::` namespace. No `log`, `exp`, `asin`, `atan2`, `abs`,
`gcd`, `simd` — those bible entries are V4.

## `fs::` builtins

{{example:files}}

| Call | Signature | Notes |
|---|---|---|
| `fs::read(path)` | `word -> word` | Stops the program with exit code 1 if the file cannot be read |
| `fs::read_checked(path)` | `word -> checked read` | Inspect only with `check result`, which has an `ok(text)` and an `err(reason)` arm |
| `fs::write(path, content)` | `word, word -> void` | |
| `fs::append(path, content)` | `word, word -> void` | |
| `fs::exists(path)` | `word -> bool` | |
| `fs::delete(path)` | `word -> bool` | **File only.** `true` when the file was removed *or was already absent*; `false` when it could not be unlinked |
| `fs::list_dir(path)` | `word -> word` | Encoded listing |
| `fs::make_dir(path)` | `word -> void` | |

There is no `fs::copy`, `fs::move`, `fs::is_file`, `fs::is_dir`,
`dir::create_all` or `dir::delete`, and no general `result<T, E>`. Most calls
report failure as `false`; `fs::read` stops the program instead, and
`fs::read_checked` is the way to handle a missing or unreadable file yourself.

### Checked calls and cleanup

When the reason matters, use the checked forms. Each returns an `int` result
handle. Ask the handle what happened, read its value, then give it back with
`fs::result_release`. A handle you do not release stays allocated until the
program ends.

| Call | Signature | Notes |
|---|---|---|
| `fs::read_ticket(path)` | `word -> int` | Read a whole file |
| `fs::write_checked(path, text)` | `word, word -> int` | |
| `fs::append_checked(path, text)` | `word, word -> int` | |
| `fs::stat_checked(path)` | `word -> int` | Look up a path; read the answer with the three calls below |
| `fs::result_ok(h)` | `int -> bool` | |
| `fs::result_missing(h)` | `int -> bool` | The path does not exist |
| `fs::result_error(h)` | `int -> word` | Readable reason when it failed |
| `fs::result_word(h)` | `int -> word` | The value of a successful read |
| `fs::result_kind(h)` | `int -> int` | After a stat: 1 file, 2 directory, 3 link, 4 other |
| `fs::result_size(h)` | `int -> int` | After a stat: size in bytes |
| `fs::result_modified_ms(h)` | `int -> int` | After a stat: last modification, ms since 1970 |
| `fs::result_release(h)` | `int -> void` | Release the handle |

{{example:files_checked}}

A `ByteBuffer` is given back the same way, with `.release()`, and a
`WordBuilder` with `finish` or `discard`.

## `process::` builtins

{{example:process_time}}

| Call | Signature |
|---|---|
| `process::args_count()` | `-> int` |
| `process::arg(i)` | `int -> word` |
| `process::env(name)` | `word -> word` |
| `process::exec(cmd)` | `word -> int` |
| `process::exec_capture(cmd)` | `word -> word` |
| `process::exit(code)` | `int -> void` |
| `process::input()` | `-> word` |
| `process::pid()` | `-> int` |
| `process::set_env(name, value)` | `word, word -> void` |

> [!warn]
> `process::args()` is **deliberately rejected** by V3 rather than exposing the
> runtime's raw `argv` pointer as a fake array handle. Use the indexed pair
> `process::args_count()` and `process::arg(i)`. Argument 0 is the executable
> path.

## `time::` builtins

| Call | Signature |
|---|---|
| `time::now_ms()` | `-> int` — milliseconds since the epoch |
| `time::monotonic_ns()` | `-> int` — nanoseconds from a monotonic clock |
| `time::sleep(ms)` | `int -> void` — pause for `ms` milliseconds |

Use `monotonic_ns()` for measuring elapsed time; it does not jump when the wall
clock is adjusted.

`time::sleep(ms)` pauses for `ms` milliseconds (inside an `oni::` green task it
parks only that task). There is no `Instant`, no `Duration`, and no duration
literals like `500.milliseconds`.

## `tcp::` builtins

| Call | Signature |
|---|---|
| `tcp::connect(host, port)` | `word, int -> int` — socket handle |
| `tcp::send(sock, data)` | `int, word -> int` |
| `tcp::recv(sock, max)` | `int, int -> word` |
| `tcp::recv_all(sock, max)` | `int, int -> word` |
| `tcp::close(sock)` | `int -> void` |

`std/http.fk` builds on these and is linked automatically on the LLVM backend.

### The newer socket API

A second, lower-level socket surface exists alongside the calls above. It adds
listening, accepting, timeouts and `ByteBuffer`-based transfer.

| Call | Signature |
|---|---|
| `tcp::socket_connect(host, port)` | `word, int -> int` |
| `tcp::socket_listen(host, port)` | `word, int -> int` |
| `tcp::socket_accept(listener)` | `int -> int` |
| `tcp::socket_local_port(sock)` | `int -> int` |
| `tcp::socket_status(sock)` | `int -> int` |
| `tcp::socket_eof(sock)` | `int -> bool` |
| `tcp::socket_set_timeout(sock, ms)` | `int, int -> void` |
| `tcp::socket_send(sock, buf, off, len)` | `int, ByteBuffer, int, int -> int` |
| `tcp::socket_send_all(sock, buf, off, len)` | `int, ByteBuffer, int, int -> int` |
| `tcp::socket_receive(sock, buf, max)` | `int, ByteBuffer, int -> int` |
| `tcp::socket_close(sock)` | `int -> void` |

> [!note]
> This is the first V3 API that can write a server, since `socket_listen` and
> `socket_accept` have no equivalent in the older `tcp::connect` family. Like
> `ByteBuffer`, it reports failure through a `status()`-style code rather than a
> `result<T, E>`.

## `ui::` builtins

A raw, indexed windowing API: `ui::create_window`, `ui::destroy_window`,
`ui::poll_events`, `ui::begin_frame`, `ui::end_frame`, `ui::clear`,
`ui::fill_rect`, `ui::stroke_rect`, `ui::fill_circle`, `ui::draw_line`,
`ui::draw_text`, `ui::measure_text`, `ui::get_width`, `ui::get_height`,
`ui::set_clip`, `ui::reset_clip`, and an `ui::event_*` family (`kind`, `key`, `pressed`, `character`, `mouse_x`,
`mouse_y`, `button`, `repeat`, `scroll_dy`, `width`, `height`, `gained`).

> [!warn]
> `std::ui` runs on the **LLVM backend, on Windows, through the Win32/GDI
> runtime only**. There is no macOS or Linux native backend, and the C backend
> has no executable shape storage for UI programs. `WindowConfig.vsync` is
> retained but ignored, events use the raw indexed API rather than an owned
> event list, and COCKPIT is a source preview, not a frozen package.

Geometry crosses this ABI as pixel-addressed `int`. Convert from `num` before
calling.

## `std::math` — integer maths

{{example:stdlib_math|source}}

| Task | Signature |
|---|---|
| `std_abs(x)` | `int -> int` |
| `std_sign(x)` | `int -> int` |
| `std_min(a, b)` / `std_max(a, b)` | `int, int -> int` |
| `std_clamp(x, lo, hi)` | `int, int, int -> int` |
| `std_pow(base, exp)` | `int, int -> int` |
| `std_gcd(a, b)` / `std_lcm(a, b)` | `int, int -> int` |
| `std_factorial(n)` | `int -> int` |
| `std_fibonacci(n)` | `int -> int` |
| `std_is_even(x)` / `std_is_odd(x)` | `int -> bool` |
| `int_to_word(n)` | `int -> word` |

## `std::string`

Listed in full in [Words & interpolation](words.html#standard-library-word-tasks).

## `std::convert`

{{example:stdlib_convert}}

| Task | Signature |
|---|---|
| `int_to_hex(n)` / `int_to_bin(n)` / `int_to_oct(n)` | `int -> word` |
| `char_to_digit(c)` | `word -> int` |
| `word_to_int_safe(s)` | `word -> int` — `0` on failure, never panics |
| `bool_to_word(b)` | `bool -> word` |
| `base_to_int(s, base)` | `word, int -> int` — since 0.16.0 |
| `hex_to_int(s)` / `bin_to_int(s)` / `oct_to_int(s)` | `word -> int` — since 0.16.0 |

Since 0.16.0 the conversions are exact for the smallest `int`.

## `std::algorithm`

See [Arrays](arrays.html#stdalgorithmfk-helpers). Since 0.16.0 arrays sort
with a stable merge sort (about 400x faster at 20,000 items),
`array_sort_word` works, and `list_sort_int` / `list_sort_word` sort typed
lists. `array_unique` works too, on a sorted array.

## `std::json`

A complete JSON parser in pure FREAK. Values are `int` handles.

{{example:stdlib_json}}

| Task | Signature |
|---|---|
| `json_init()` | `-> void` — call once before parsing |
| `json_parse(source)` | `word -> int` |
| `json_stringify(handle)` | `int -> word` |
| `json_get_type(h)` | `int -> word` — `o`, `a`, `s`, `n`, `b`, `z` |
| `json_get_str(h)` / `json_get_int(h)` / `json_get_bool(h)` | `int -> word` / `int` / `bool` |
| `json_is_null(h)` | `int -> bool` |
| `json_obj_len(h)` / `json_obj_has(h, key)` / `json_obj_get(h, key)` / `json_obj_key_at(h, i)` | object access |
| `json_arr_len(h)` / `json_arr_get(h, i)` | array access |
| `json_get_num(h)` | `int -> num` |
| `json_ok()` / `json_last_error()` / `json_error_pos()` | `-> bool` / `word` / `int` — the last parse error, since 0.16.0 |
| `json_new_null()`, `json_new_bool(b)`, `json_new_int(i)`, `json_new_num(n)`, `json_new_str(s)`, `json_new_array()`, `json_new_object()` | build values, since 0.16.0 |
| `json_arr_push(arr, child)` / `json_obj_set(obj, key, child)` | `-> void` — since 0.16.0 |
| `json_stringify_pretty(h, indent)` | `int, int -> word` — since 0.16.0 |

Since 0.16.0 `json_stringify` escapes strings, so its output is always valid
JSON, and numbers round-trip exactly. A parse error is state you query with
`json_ok()` instead of printed text. The parser is iterative with no container
cap, so large documents no longer crash it.

## `std::version`

Semantic-version parsing and constraint matching — the machinery behind
Hangar's dependency resolution.

{{example:stdlib_version}}

| Task | Signature |
|---|---|
| `ver_parse(version)` | `word -> word` — an encoded parse result |
| `ver_major` / `ver_minor` / `ver_patch` | `word -> int` |
| `ver_pre` / `ver_build` / `ver_to_string` | `word -> word` |
| `ver_compare(a, b)` | `word, word -> int` |
| `ver_eq` / `ver_lt` / `ver_gt` / `ver_lte` / `ver_gte` | `word, word -> bool` |
| `ver_bump_major` / `ver_bump_minor` / `ver_bump_patch` | `word -> word` |
| `ver_satisfies(version, constraint)` | `word, word -> bool` |
| `version_matches_constraint(version, constraint)` | `word, word -> bool` |

Since 0.16.0 pre-releases order by the SemVer spec
(`1.0.0-alpha.2 < 1.0.0-alpha.10 < 1.0.0-beta`), and Hangar's constraint
resolution follows it.

## `std::http`

The HTTP/1.1 client in `std/http.fk`, linked automatically on the LLVM backend.
Since 0.16.0 it decodes chunked bodies, caps response size, and adds
`http_resp_header(resp, name)`, `http_patch(...)` and the general
`http_request(method, host, path, port, content_type, body)`.

## `std::http_server`

Linked by `use std::http_server`. Since 0.16.0 every connection is served from
one event loop per process (epoll on Linux, kqueue on macOS, WSAPoll on
Windows), so a slow client only holds its own connection.

| Task | Effect |
|---|---|
| `http_set_keep_alive(server, idle_ms, max_requests)` | Keep-alive and pipelining; on by default (5 s, 1000 requests). `0` turns it off |
| `http_set_workers(server, n)` | Fork `n` worker processes sharing the listener; `0` means one per CPU. `FREAK_HTTP_WORKERS=n` does the same |
| `http_worker_index(server)` | Which worker this is |
| `http_set_max_connections(server, n)` | Open connections per worker, default 4096 |

> [!warn]
> **What changed in 0.16.0 for existing servers.** `send_text` / `send_bytes`
> return `1` once the response is queued, and the write finishes
> asynchronously. Releasing a request without answering it closes the
> connection. State in memory is per worker, so open sockets and database
> connections after the first `next_request`: forked workers share anything
> opened before it.

## `std::crypto` and `std::random`

Both since 0.16.0, each linked by its `use` line.

{{example:stdlib_crypto}}

| Task | Signature |
|---|---|
| `crypto_sha256(data, out)` | `ByteBuffer, ByteBuffer -> bool` — 32 bytes into `out` |
| `crypto_hmac_sha256(key, message, out)` | `ByteBuffer, ByteBuffer, ByteBuffer -> bool` |
| `crypto_pbkdf2_sha256(password, salt, rounds, length, out)` | PBKDF2-HMAC-SHA-256 |
| `random_secure_int()` / `random_secure_bits63()` | `-> int` |
| `random_secure_below(n)` / `random_secure_range(lo, hi)` | Unbiased, `hi` inclusive |
| `random_secure_hex(bytes)` | `int -> word` — `2 * bytes` hex digits |
| `random_secure_fill(out, count)` | `ByteBuffer, int -> bool` |

`std::random` draws only from the operating system's secure generator. There
is no weaker fallback: if the OS source fails, the call fails.

## `std::tls`

Since 0.16.0, linked by `use std::tls`: a TLS 1.2/1.3 client and server over
the `tcp::socket_*` sockets, built on vendored, unmodified Mbed TLS 3.6.8 LTS.
No system OpenSSL is needed, and programs that don't `use std::tls` don't carry
it. Certificate and hostname verification are on by default; it supports a
custom CA file, client certificates, SNI, ALPN, and the RFC 5929
`tls-server-end-point` channel binding. Non-blocking sessions return
`TLS_WANT_READ` / `TLS_WANT_WRITE` and pair with `tls_flush`.
`tls_closed_cleanly` tells a real `close_notify` from a truncated stream.

## `std::ffi`

The C type aliases and memory helpers for calling C libraries, since 0.16.0.
See [extern & FFI](ffi.html).

## `oni::` green tasks

Since 0.16.0, `oni::summon("task_name", arg)` starts a stackful green task on
the current OS thread. The first argument is a string literal naming a
top-level `task (int) -> void` or `task (int) -> int`. Inside an oni,
`tcp::socket_*` calls and `time::sleep` park the task instead of blocking the
thread. It is the hook under the separate **hyakki** async runtime package.
Limits for now: one OS thread, a stack overflow in an oni crashes like one in
`main`, and file, process, HTTP client and `http_server` calls still block.
`oni` is a reserved builtin namespace.

## Modules that do not exist

The bible's Section 7 lists many more. None of these are in V3:

`std::iter` (`.map`, `.filter`, `.fold`, …), `Map<K,V>`, `Set<T>` and
`Lineup<T>` from `std::collections`, `std::io` beyond `say` / `ask`,
`std::thread`, `std::anime`, `std::narrative`,
`std::mem` (`Shared`, `Weak`, `size_of`, `alloc`), `std::os`,
`std::panic`, `std::regex`.

Partially covered, in a V3-specific shape rather than the bible's:

| Bible module | V3 equivalent |
|---|---|
| `std::collections` `List<T>` | Typed `List<T>` with indexing, `push`/`pop`, `contains`/`join` and `==`; sorting through `list_sort_*` |
| `std::bytes` `ByteBuffer` | The builtin `ByteBuffer` type |
| `std::word` `WordBuilder` | `word_builder::*` over an `int` handle |
| `std::net` | `tcp::socket_*`, including listen and accept |
| `std::test` | `use std::test` links `test_fail`, `test_assert`, `test_assert_int` and `test_assert_word`; no `test` blocks or vibes ratings |

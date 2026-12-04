# Lists & arrays

> V3 has two collection surfaces: a typed `List<T>`, and an older untyped handle. Know which one you are holding.

This is the one part of V3 with genuine overlap, because `List<T>` was added on
top of a pre-existing untyped array. Both still work, and they are not
interchangeable everywhere.

| | `List<T>` | Legacy handle |
|---|---|---|
| Type | `List<int>`, `List<word>`, `List<Shape>`, … | `int` |
| Created by | `[a, b, c]`, `List::new()`, `List::with_capacity(n)`, `List::filled(v, n)` | `array_new()` |
| Element type | Checked | Always `word` |
| Length | `list.length()` | `array_len(h)` |
| Read | `list[i]` | `array_get(h, i)` |
| Write | `list[i] = v` (not on a `fixed` list) | `array_set(h, i, v)` |
| Append | `list.push(v)` | `array_push(h, v)` |
| Remove | `list.pop()` | — |
| Accepted by `array_*` builtins | yes, when `List<word>` | yes |
| Accepted by `std/algorithm.fk` tasks | **no** | yes |

## The List type

The element type must be a scalar — `int`, `num`, `word`, `bool` — or the name
of a shape. There is no nesting: `List<List<int>>` does not parse.

{{example:lists}}

Rules worth pinning down:

- **`[a, b, c]` infers `List<T>`** from its elements, all of which must share
  one type. Numbers stay numbers; no conversion to `word` is needed.
- **`.length()` is a method**, not a field. `list.length` reports
  *"non-shape value has no fields"*.
- **A `fixed` or `grounded` list cannot be changed.** Indexed assignment or a
  mutating method on one reports *"fixed pilot cannot be modified"*. A plain
  `pilot` list can be changed.
- **`List::filled(value, count)`** builds a pre-populated list and takes its
  element type from `value`.
- Indexing a shape element chains: `contacts[0].tag`.

### Growing a list

As of **v0.14.2** lists grow. This is the biggest change to the type since it
was introduced, and it removes most reasons to reach for the legacy handle.

| Method | Signature | Notes |
|---|---|---|
| `.push(value)` | `T -> void` | Append |
| `.pop()` | `-> T` | Remove and return the last element |
| `.length()` | `-> int` | |
| `.capacity()` | `-> int` | Allocated slots; starts at 8 and doubles |
| `.reserve(n)` | `int -> void` | Grow the capacity up front |
| `.clear()` | `-> void` | Length to zero, capacity kept |

```fk
pilot mut xs: List<int> = List::new()
xs.push(10)
xs.push(20)
say word_from_int(xs.pop())     -- 20
say word_from_int(xs.length())  -- 1
```

Constructors: `List::new()`, `List::with_capacity(n)`, `List::filled(v, n)`, or
a literal.

Mutating methods work on any list that is not `fixed` or `grounded`.

Still missing: `insert`, `remove` and any iterator. Sorting a list goes
through `list_sort_int` / `list_sort_word` from
[std/algorithm.fk](#stdalgorithmfk-helpers). In 0.16.0 they sort the list you
pass **in place** and give back that same list, not a copy.

### Searching, joining and comparing

Since 0.16.0 a list of `int`, `num`, `bool` or `word` has `.contains(x)` and
`.join(sep)`, `word.split(sep)` gives back a `List<word>`, and `==` on two
lists compares their contents. All of it works on both backends.

{{example:list_methods}}

Lists of shapes have no `.contains` yet.

### Where a List may appear

| Position | Allowed |
|---|---|
| `pilot` / `fixed pilot` binding | yes |
| Task parameter | yes |
| Task return type | yes |
| **Shape field** | **no** |

> [!warn]
> A shape field cannot hold a list:
>
> ```text
> type error: V3 owned shape fields do not yet support List values
> ```
>
> Store a legacy `int` array handle in the field instead, or keep the list in a
> separate binding beside the shape.

> [!note]
> With `push`/`pop` landed, `List<T>` is now the default choice. The legacy
> handle is worth keeping for two things only: reaching the
> `std/algorithm.fk` helpers, which are declared `handle: int`, and storing a
> collection in a shape field, which `List<T>` still cannot do.

## The legacy handle

`array_new()` returns an `int` handle to a runtime array whose elements are
always `word`. Store other types by converting them in and out.

{{example:arrays}}

| Call | Signature |
|---|---|
| `array_new()` | `-> int` |
| `array_push(h, value)` | `word-array, word -> void` |
| `array_get(h, i)` | `word-array, int -> word` |
| `array_set(h, i, value)` | `word-array, int, word -> void` |
| `array_len(h)` | `word-array -> int` |
| `array_release(h)` | `word-array -> void` |
| `word_join(h)` | `int -> word` |

`word-array` is a checker-internal marker meaning "either an `int` handle or a
`List<word>`" — it is not a type you can write in source. That is why the
`array_*` builtins accept both, while a user-declared task with `handle: int`
accepts only the handle.

## Mixing the two

{{example:array_literal}}

The rule that follows from the table above: **builtins bridge, library tasks do
not.**

```fk
pilot names: List<word> = ["b", "a"]

say word_from_int(array_len(names))   -- fine: builtin, accepts word-array
say array_get(names, 0)               -- fine

-- array_join is a task in std/algorithm.fk declared `handle: int`:
-- say array_join(names, ",")
--   type error: call to 'array_join' argument 1 expects int, got List<word>
```

If you need the library helpers, build a legacy handle with `array_new()`.

## Iterating

`for each item in items { }` walks a `List<T>`. A legacy array handle has no
element type, so `for each` refuses it: *"for each requires a list with a known
element type"*. When you need the position as well, keep an index and use a
counted loop:

```fk
pilot mut i: int = 0
repeat items.length() times {
    say items[i]
    i += 1
}
```

`repeat N times` evaluates its count once, so growing the collection inside the
loop will not extend the iteration.

### Transform, filter and reduce

V3 has no closures, so there is no `map` or `filter` that takes a function. The
same work is a `for each` loop that pushes into a new list, one small task per
step. Sums, minimums and maximums of a legacy array are also in
[std/algorithm.fk](#stdalgorithmfk-helpers).

{{example:list_transform_reduce|source}}

## std/algorithm.fk helpers

Plain FREAK source, linked by `freak build` and `freak run` (not `freak check`).
Every `array_*` helper takes a **legacy `int` handle**; the `list_sort_*`
helpers take a `List`.

| Task | Signature | Notes |
|---|---|---|
| `array_sort_int(h)` | `int -> void` | In place, numeric order. A stable merge sort since 0.16.0 |
| `array_sort_word(h)` | `int -> void` | In place, byte order. Works since 0.16.0 |
| `list_sort_int(xs)` / `list_sort_word(xs)` | `List<T> -> List<T>` | Sorts in place and gives back the same list. Since 0.16.0 |
| `array_binary_search_int(h, target)` | `int, int -> int` | Index or `-1`; needs a sorted array |
| `array_reverse(h)` | `int -> void` | In place |
| `array_find(h, target)` | `int, word -> int` | Index or `-1` |
| `array_contains(h, target)` | `int, word -> bool` | |
| `array_count(h, target)` | `int, word -> int` | |
| `array_copy(h)` | `int -> int` | New handle, shallow copy |
| `array_join(h, sep)` | `int, word -> word` | |
| `array_sum_int(h)` | `int -> int` | |
| `array_max_int(h)` / `array_min_int(h)` | `int -> int` | |

{{example:algorithm_sorting}}

> [!warn]
> **`array_unique(h)` is broken**, re-confirmed against the compiler that
> verified this site: it returns `0` and leaves the array empty. Remove
> duplicates yourself after sorting, by comparing each element with the one
> before it.
>
> `array_sort_word` segfaulted up to 0.15.x; 0.16.0 rewrote it in FREAK and it
> sorts correctly now.

## Memory

`array_release(h)` frees a legacy array. V3 has no garbage collector and no
automatic drop, so a long-running program that allocates in a loop must
release. Do not use a handle after releasing it, and do not release twice.

`List<T>` values have no explicit release call.

## Passing collections to tasks

A legacy handle is just an `int`, so it passes freely and the callee mutates
the caller's array — the standard way to return a collection:

```fk
task fill(out: int) -> void {
    array_push(out, "alpha")
    array_push(out, "bravo")
}

task main() -> void {
    pilot items: int = array_new()
    fill(items)
    say word_from_int(array_len(items))
    array_release(items)
}
```

A `List<T>` can also be a parameter or return type, since `parser_take_type`
accepts the annotation in both positions.

## Maps and sets

Still none. `Map<K,V>`, `Set<T>` and `Lineup<T>` do not exist, and the
`{ "k": v }` map literal does not parse. For small lookups, use two parallel
collections and `array_find`.

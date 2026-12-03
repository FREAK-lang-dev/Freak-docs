# Lists

> Keep any number of values of one type in order, grow and shrink the collection, and walk through it.

A shape holds a fixed set of named values. A *list* holds any number of values
of the same type, in order, and can grow and shrink while the program runs. It
is FREAK's everyday collection, what other languages call an array, a vector or
a slice. This chapter covers:

- writing a list, reading and changing its elements
- `push`, `pop`, `length`, and walking a list with `for each`
- the other ways to make a list, and its capacity
- searching, joining, comparing and sorting
- lists of shapes
- lists are handles, like shapes
- what a list cannot hold
- the older array handles you will meet in existing code

## A first list

A list literal is values in square brackets, separated by commas:

{{example:book_lists_basics}}

`[40, 75, 20]` is a `List<int>`: a list whose elements are ints. The type in
angle brackets is the *element type*, and the compiler works it out from the
values, as it does for a pilot.

- `fuel.length()` is the number of elements.
- `fuel[0]` is the first element. Positions, called *indexes*, count from 0, so
  the last element of a list of three is `fuel[2]`.
- `fuel[2] = 25` replaces an element.
- `fuel.push(90)` adds an element at the end, and `fuel.pop()` removes the last
  one and gives it back.
- `for each amount in fuel` runs its block once per element, in order, with
  `amount` holding the element. Chapter 5 introduced it.

`fuel` is a plain `pilot`. Changing the elements of a list, or pushing and
popping, does not give the pilot a different list, so it does not need `mut`,
in the same way that changing a shape's fields did not in Chapter 8.

### Every element has one type

All the elements of a list have the element type. A list that mixes types does
not build:

{{diagnostic:book_list_mixed}}

### Indexes are checked when the program runs

An index past the end stops the program. `fuel[3]` on a list of three, or
`pop()` on an empty list, prints a message like this to the error stream and
ends the program with exit code 1:

```text
FREAK: array index 3 out of bounds (len 3)
```

The compiler cannot catch these, because the length of a list is only known
while the program runs. Check `length()` before an index you are not sure of.

## Making lists

A literal is the common way, but not the only one:

{{example:book_lists_build}}

| Expression | Gives |
|---|---|
| `[a, b, c]` | a list of these elements |
| `List::new()` | an empty list; write the type on the pilot, `pilot names: List<word> = ...` |
| `List::filled(value, n)` | `n` copies of `value` |
| `List::with_capacity(n)` | an empty list with room for `n` elements |

An empty list gives the compiler no elements to work out a type from, so you
write the type down: `List<word>`, `List<int>`, `List<Contact>`.

The *capacity* of a list is how many elements it has room for before it has to
find a bigger block of memory. It grows by itself as you push, so you never
have to manage it. When you know you are about to push thousands of elements,
`List::with_capacity(n)` or `reserve(n)` gets the room in one step. `clear()`
removes every element and keeps the room.

| Method | Does |
|---|---|
| `length()` | the number of elements |
| `push(x)` | adds `x` at the end |
| `pop()` | removes the last element and gives it back |
| `clear()` | removes every element |
| `capacity()` | the room the list has |
| `reserve(n)` | makes room for at least `n` elements |
| `contains(x)` | `true` if an element equals `x` |
| `join(separator)` | the elements as one word, separator between them |

## Searching, joining and comparing

{{example:book_lists_search}}

`contains` and `join` work on lists of `int`, `num`, `bool` and `word`. `==`
on two lists compares their elements, in order: two lists are equal when they
have the same length and equal elements in every position. `split`, from
Chapter 6, is the way back from a word to a list.

There is no `index_of`, `insert` or `remove` yet. Write a loop when you need
one of them.

## Sorting

The standard library has two sorting tasks, `list_sort_int` and
`list_sort_word`:

{{example:book_lists_sort}}

Look at the second line of output. `list_sort_int` gives back the sorted list,
and the list you passed in is sorted too: they sort in place and give back the
same list. If you need the original order as well, push the elements into a new
list with a loop and sort that one. Words sort by bytes, as Chapter 6
explained, so `Hayase` with its capital letter comes before `kagami`.

This listing builds in the default mode only. Under `--strict-borrow`, passing
`ranges` to the task moves it, so it cannot be printed afterwards.

## Lists of shapes

The element type can be a shape. Indexing and field access chain:
`contacts[0].tag` is the tag of the first contact.

{{example:book_lists_shapes}}

`contacts[1].range -= 2` changes a field of an element in place. The loop
looks at each contact in turn and remembers the closest. `closest` holds a
contact, so the last line prints its fields.

A list literal can spread over several lines, one element per line, as long as
commas separate them.

## Lists are handles

A list value is a handle, like a shape. Passing one to a task or assigning it
to another pilot shares the list instead of copying it:

{{example:book_lists_handles}}

`add_contact` pushes onto the caller's list, and `same.push(5)` changes
`ranges`. Everything Chapter 7 said about shapes applies: under
`--strict-borrow` a list has one owner and passing it to a task moves it, so
this listing builds in the default mode only. A task that changes a list in
strict mode takes it and gives it back.

## What a list cannot hold

V3 lists have two limits you will hit. A list cannot contain lists:

{{diagnostic:book_list_nested}}

The message is odd, naming the same type twice, but the rule is plain: there
are no lists of lists in V3. A grid is usually stored as one flat list, with
the element for row `r` and column `c` at index `r * width + c`.

And a shape field cannot be a list:

{{diagnostic:book_list_in_shape}}

The usual way round it is to keep the list beside the shape, in its own pilot.
The other way is the older array handle, which the next section describes.

## The older array handles

Before `List<T>` existed, V3 had arrays that you reach through numbered
handles. You will see them in existing code and in parts of the standard
library, and one thing they can do that a list cannot is live in a shape
field, because the handle is just an int.

{{example:book_lists_legacy}}

| Call | Does |
|---|---|
| `array_new()` | a new, empty array, as an int handle |
| `array_push(h, w)` | adds the word `w` at the end |
| `array_get(h, i)` | the word at index `i` |
| `array_set(h, i, w)` | replaces the word at index `i` |
| `array_len(h)` | the number of elements |
| `array_release(h)` | frees the array; the handle must not be used again |

The elements of a handle array are always words. Numbers go in through
`to_word()` and come out through `parse_int()`. Release the array with
`array_release` when you are done with it, as the listing does.

For new code, prefer `List<T>`. It checks the element type and has methods. The [lists reference](arrays.html) covers the handle API in full,
and how the two kinds of collection mix.

## In V4

V4 has `List<T>` with literals, `push`, `length`, indexing and `for each`:

{{v4:lists}}

It can also do what V3 cannot, and nest lists:

{{v4:nested_lists}}

Several methods V3 has are not in the preview yet. `pop` is one:

{{v4:list_pop}}

`contains`, `join`, `List::new` and `==` on lists are missing too. An index out
of range stops a V4 program with a message, as in V3.

## Planned

> [!planned]
> The specification gives lists `insert`, `remove`, `sort` and iterator
> methods such as `map` and `filter`, and adds `Map`, `Set` and `Lineup` beside
> them. V3 has none of these. V4 has `Map` and `Set`, which Chapter 37 covers.

## Summary

A `List<T>` holds any number of values of one type. Write one with `[a, b,
c]`, or build one with `List::new()`, `List::filled` or
`List::with_capacity`. Index from 0, change elements with `xs[i] = v`, grow
with `push`, shrink with `pop`, and walk with `for each`. An index past the end
stops the program. `contains`, `join` and `==` work on lists of scalars, and
`list_sort_int` and `list_sort_word` sort in place.

Lists are handles, like shapes. In V3 a list cannot hold lists, and a shape
cannot hold a list. The older `array_*` handles fill that second gap.

Part II ends with Chapter 10, on bytes, which is still to be written. The next
written chapter is [Chapter 14](book-handling-failure.html), on handling
failure.

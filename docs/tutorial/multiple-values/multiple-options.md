# Multiple CLI Options

You can declare a *CLI option* that can be used multiple times, and then get all the values.

For example, let's say you want to accept several users in a single execution.

For this, use the standard Python `list` to declare it as a list of `str`:

{* docs_src/multiple_values/multiple_options/tutorial001.py hl[9] *}

You will receive the values as you declared them, as a `list` of `str`.

Check it:

<div class="termy">

```console
// The default value is 'None'
$ uv run python main.py

No provided users (raw input = None)
Aborted!

// Now pass a user
$ uv run python main.py --user Camila

Processing user: Camila

// And now try with several users
$ uv run python main.py --user Camila --user Rick --user Morty

Processing user: Camila
Processing user: Rick
Processing user: Morty
```

</div>

## Multiple `float`

The same way, you can use other types and they will be converted by **Typer** to their declared type:

{* docs_src/multiple_values/multiple_options/tutorial002.py hl[9] *}

Check it:

<div class="termy">

```console
$ uv run python main.py

The sum is 0

// Try with some numbers
$ uv run python main.py --number 2

The sum is 2.0

// Try with some numbers
$ uv run python main.py --number 2 --number 3 --number 4.5

The sum is 9.5
```

</div>

## Unique values with `set` and `frozenset`

You can use a `set` to get each value only once, even if it's passed several times.

A `frozenset` works the same way, and you can't add or remove items after it's created.

{* docs_src/multiple_values/multiple_options/tutorial003.py hl[10:11] *}

<div class="termy">

```console
$ uv run python main.py --user Rick --user Morty --user Rick

Hello Morty
Hello Rick

$ uv run python main.py --user Rick --user Morty --exclude Rick

Hello Morty
```

</div>

Neither type keeps the order of the values. Here we use `sorted()` to greet the users in alphabetical order.

You can also use a [tuple with any number of values](arguments-with-multiple-values.md#tuples-with-any-number-of-values), like `tuple[str, ...]`, to keep the order and duplicates.

## Validate the number of items

For a collection like a `list`, `min_length` and `max_length` check how many items it has.

To check the length of each string or apply a `pattern` to it, use Pydantic's `Field()` inside `Annotated` for the item type.

{* docs_src/multiple_values/multiple_options/tutorial004.py hl[8,12] *}

Here, you have to pass at least two users, and each username must have at least three characters.

<div class="termy">

```console
$ uv run python main.py --user Rick --user Morty

Hello Rick
Hello Morty
```

</div>

# CLI Arguments with Multiple Values

*CLI arguments* can also receive multiple values.

You can define the type of a *CLI argument* using `list`.

{* docs_src/multiple_values/arguments_with_multiple_values/tutorial001.py hl[9] *}

And then you can pass it as many *CLI arguments* of that type as you want:

<div class="termy">

```console
$ uv run python main.py ./index.md ./first-steps.md woohoo!

This file exists: index.md
woohoo!
This file exists: first-steps.md
woohoo!
```

</div>

/// tip

We also declared a final *CLI argument* `celebration`, and it's correctly used even if we pass an arbitrary number of `files` first.

///

/// note

A `list` can only be used in the last command (if there are subcommands), as this will take anything to the right and assume it's part of the expected *CLI arguments*.

///

You can also use [`set` and `frozenset`](multiple-options.md#unique-values-with-set-and-frozenset) to get each value only once.

## Tuples with any number of values

Use `tuple[int, ...]` to receive any number of integers as a tuple. The three dots (`...`) are part of the type annotation.

{* docs_src/multiple_values/arguments_with_multiple_values/tutorial003.py hl[7] *}

<div class="termy">

```console
$ uv run python main.py 2 1 2

(2, 1, 2)
```

</div>

Just like a `list`, a tuple keeps the order of the values, including duplicates.

## *CLI arguments* with tuples

If you want a specific number of values and types, you can use a tuple, and it can even have default values:

{* docs_src/multiple_values/arguments_with_multiple_values/tutorial002.py hl[10:13] *}

Check it:

<div class="termy">

```console
// Check the help
$ uv run python main.py --help

Usage: main.py [OPTIONS] [names]...

Arguments:
  names... <str,str,str>  Select 3 characters to play with  [default: Harry, Hermione, Ron]

Options:
  --help                Show this message and exit.

// Use it with its defaults
$ uv run python main.py

Hello Harry
Hello Hermione
Hello Ron

// If you pass an invalid number of arguments you will get an error
$ uv run python main.py Draco Hagrid

Error: Argument 'names' takes 3 values

// And if you pass the exact number of values it will work correctly
$ uv run python main.py Draco Hagrid Dobby

Hello Draco
Hello Hagrid
Hello Dobby
```

</div>

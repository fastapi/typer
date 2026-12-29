# Enum - Choices

Use Python's [`enum.StrEnum`](https://docs.python.org/3/library/enum.html#enum.StrEnum) to give a *CLI parameter* a fixed set of string choices.

{* docs_src/parameter_types/enum/tutorial001.py hl[1,6:9,16:17] *}

/// tip

Your function receives a `NeuralNetwork` member. For example, passing `--network conv` gives you `NeuralNetwork.conv`, which prints as `conv`.

///

Check it:

<div class="termy">

```console
$ uv run python main.py --help

// Notice the predefined values <simple|conv|lstm>
Usage: main.py [OPTIONS]

Options:
  --network <simple|conv|lstm>  [default: simple]
  --help                        Show this message and exit.

// Try it
$ uv run python main.py --network conv

Training neural network of type: conv

// Invalid value
$ uv run python main.py --network capsule

Usage: main.py [OPTIONS]
Try "main.py --help" for help.

Error: Invalid value for '--network': 'capsule' is not one of 'simple', 'conv', 'lstm'.

// Note that enums are case sensitive by default
$ uv run python main.py --network CONV

Usage: main.py [OPTIONS]
Try "main.py --help" for help.

Error: Invalid value for '--network': 'CONV' is not one of 'simple', 'conv', 'lstm'.
```

</div>

### Case insensitive Enum choices

You can make an `Enum` (choice) *CLI parameter* be case-insensitive with the `case_sensitive` parameter:

{* docs_src/parameter_types/enum/tutorial002.py hl[19] *}

And then the values of the `Enum` will be checked no matter if lower case, upper case, or a mix:

<div class="termy">

```console
// Notice the upper case CONV
$ uv run python main.py --network CONV

Training neural network of type: conv

// A mix also works
$ uv run python main.py --network LsTm

Training neural network of type: lstm
```

</div>

### List of Enum values

A *CLI parameter* can also take a list of `Enum` values:

{* docs_src/parameter_types/enum/tutorial003.py hl[17] *}

This works just like any other parameter value taking a list of things:

<div class="termy">

```console
$ uv run python main.py --help

// Notice the default values being shown
Usage: main.py [OPTIONS]

Options:
  --groceries <list[Eggs|Bacon|Cheese]>   [default: Eggs, Cheese]
  --help                                  Show this message and exit.

// Try it with the default values
$ uv run python main.py

Buying groceries: Eggs, Cheese

// Try it with a single value
$ uv run python main.py --groceries "Eggs"

Buying groceries: Eggs

// Try it with multiple values
$ uv run python main.py --groceries "Eggs" --groceries "Bacon"

Buying groceries: Eggs, Bacon
```

</div>

### Literal choices

You can also use `Literal` to represent a set of possible predefined choices, without having to use an `Enum`:

{* docs_src/parameter_types/enum/tutorial004.py hl[10] *}

<div class="termy">

```console
$ uv run python main.py --help

// Notice the predefined values <simple|conv|lstm>
Usage: main.py [OPTIONS]

Options:
  --network <simple|conv|lstm>  [default: simple]
  --help                        Show this message and exit.

// Try it
$ uv run python main.py --network conv

Training neural network of type: conv

// Invalid value
$ uv run python main.py --network capsule

Usage: main.py [OPTIONS]
Try "main.py --help" for help.

Error: Invalid value for '--network': 'capsule' is not one of 'simple', 'conv', 'lstm'.
```

</div>

### Lists and tuples with `Literal`

You can also use `Literal` for each item in a `list` or for a specific position in a `tuple`.

{* docs_src/parameter_types/enum/tutorial005.py hl[10:11] *}

<div class="termy">

```console
$ uv run python main.py 2 chocolate --topping nuts --topping fudge

2 scoops of chocolate with nuts and fudge
```

</div>

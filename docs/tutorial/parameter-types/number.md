# Number

You can use `ge` and `le` to validate numbers in *CLI arguments* and *CLI options*.

* `ge` means **greater than or equal to**.
* `le` means **less than or equal to**.

You can use either one or both.

{* docs_src/parameter_types/number/tutorial001.py hl[10:12] *}

For example, with `ge=18`, an age of `18` is valid, but `17` isn't.

/// note

Typer 0.33.0 added `ge` and `le` and deprecated `min` and `max`.

If you need to support older versions of Typer, you can still use `min` and `max`.

///

Check it:

<div class="termy">

```console
$ uv run python main.py --help

// Notice the extra range information in the help text for --age and --score
Usage: main.py [OPTIONS] {ID}

Arguments:
  ID <int range>  [0<=x<=1000; required]

Options:
  --age <int range>      [default: 20; x>=18]
  --score <float range>  [default: 0; x<=100]
  --help                 Show this message and exit.

// Pass all the CLI parameters
$ uv run python main.py 5 --age 20 --score 90

ID is 5
--age is 20
--score is 90.0

// Pass an invalid ID
$ uv run python main.py 1002

Usage: main.py [OPTIONS] {ID}
Try "main.py --help" for help.

Error: Invalid value for 'ID': Input should be less than or equal to 1000

// Pass an invalid age
$ uv run python main.py 5 --age 15

Usage: main.py [OPTIONS] {ID}
Try "main.py --help" for help.

Error: Invalid value for '--age':  Input should be greater than or equal to 18

// Pass an invalid score
$ uv run python main.py 5 --age 20 --score 100.5

Usage: main.py [OPTIONS] {ID}
Try "main.py --help" for help.

Error: Invalid value for '--score': Input should be less than or equal to 100

// But as we didn't specify a minimum score, this is accepted
$ uv run python main.py 5 --age 20 --score -5

ID is 5
--age is 20
--score is -5.0
```

</div>

## Greater than and less than

To exclude a limit, use `gt` (**greater than**) or `lt` (**less than**).

Here, `probability` has to be greater than `0` and less than `1`.

{* docs_src/parameter_types/number/tutorial006.py hl[9] *}

So, `0.5` is valid, but `0` and `1` aren't.

You can combine `gt` with `le`, or `ge` with `lt`. For example, `gt=0, le=1` accepts `1` but not `0`.

## Clamping numbers

You might want to, instead of showing an error, use the closest minimum or maximum valid values.

You can use `clamp=True` with `ge` or `le`. You can't use it with `gt` or `lt`, as the limit itself isn't a valid value.

{* docs_src/parameter_types/number/tutorial002.py hl[10:12] *}

And then, when you pass data that is out of the valid range, it will be "clamped", the closest valid value will be used:

<div class="termy">

```console
// ID doesn't have clamp, so it shows an error
$ uv run python main.py 1002

Usage: main.py [OPTIONS] {ID}
Try "main.py --help" for help.

Error: Invalid value for 'ID': Input should be less than or equal to 1000

// But --rank and --score use clamp
$ uv run python main.py 5 --rank 11 --score -5

ID is 5
--rank is 10
--score is 0.0
```

</div>

## Counter *CLI options*

You can make a *CLI option* work as a counter with the `count` parameter:

{* docs_src/parameter_types/number/tutorial003.py hl[9] *}

It means that the *CLI option* will be like a boolean flag, e.g. `--verbose`.

And the value you receive in the function will be the amount of times that `--verbose` was added:

<div class="termy">

```console
// Check it
$ uv run python main.py

Verbose level is 0

// Now use one --verbose
$ uv run python main.py --verbose

Verbose level is 1

// Now 3 --verbose
$ uv run python main.py --verbose --verbose --verbose

Verbose level is 3

// And with the short name
$ uv run python main.py -v

Verbose level is 1

// And with the short name 3 times
$ uv run python main.py -v -v -v

Verbose level is 3

// As short names can be put together, this also works
$ uv run python main.py -vvv

Verbose level is 3
```

</div>

## Decimal numbers

Let's say you want to calculate the total price of several items.

You can use Python's [`Decimal`](https://docs.python.org/3/library/decimal.html) for the price and Pydantic's `NonNegativeInt` to make sure the quantity isn't negative.

{* docs_src/parameter_types/number/tutorial004.py hl[1,4,10:11] *}

<div class="termy">

```console
$ uv run python main.py 0.10 --quantity 3

Total: 0.30
```

</div>

As `price` is already a `Decimal`, when you multiply `0.10` by `3` you get `0.30`, including that last zero.

## Finite numbers

If you want to receive a `float` and make sure it's not infinity or `NaN`, you can use Pydantic's `FiniteFloat`.

{* docs_src/parameter_types/number/tutorial005.py hl[2,8] *}

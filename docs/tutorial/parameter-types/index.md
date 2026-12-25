# CLI Parameter Types

You can use several data types for the *CLI options* and *CLI arguments*, and you can add data validation requirements too.

## Data conversion

When you declare a *CLI parameter* with some type **Typer** will convert the data received in the command line to that data type.

For example:

{* docs_src/parameter_types/index/tutorial001.py hl[7] *}

In this example, the value received for the *CLI argument* `name` will be treated as `str`.

The value for the *CLI option* `--age` will be converted to an `int` and `--height-meters` will be converted to a `float`.

And as `female` is a `bool` *CLI option*, **Typer** will convert it to a "flag" `--female` and the counterpart `--no-female`.

And here's how it looks like:

<div class="termy">

```console
$ uv run python main.py --help

// Notice how --age is an 'int' (integer) and --height-meters is a 'float'
Usage: main.py [OPTIONS] {name}

Arguments:
  name <str>  [required]

Options:
  --age <int>               [default: 20]
  --height-meters <float>   [default: 1.89]
  --female / --no-female    [default: female]
  --help                    Show this message and exit.

// Call it with CLI parameters
$ uv run python main.py Camila --age 15 --height-meters 1.70 --female

// All the data has the correct Python type
name is Camila, of type: <class 'str'>
--age is 15, of type: <class 'int'>
--height-meters is 1.7, of type: <class 'float'>
--female is True, of type: <class 'bool'>

// And if you pass an incorrect type
$ uv run python main.py Camila --age 15.3

Usage: main.py [OPTIONS] {name}
Try "main.py --help" for help.

Error: Invalid value for '--age': Input should be a valid integer, unable to parse string as an integer

// Because 15.3 is not an integer.
```

</div>

## Validate and transform values with Pydantic

Imagine you want to reserve a seat at a concert. The seat number must be positive, and you want to print the row letter in uppercase.

You can use Pydantic's `PositiveInt` for the seat number. With `AfterValidator(str.upper)`, Pydantic converts the row to uppercase after validating it as a string.

{* docs_src/parameter_types/index/tutorial002.py hl[4,11:12] *}

<div class="termy">

```console
$ uv run python main.py 2 --row b

Row B, seat 2

$ uv run python main.py 0

Usage: main.py [OPTIONS] {seat}
Try 'main.py --help' for help.

Error: Invalid value for 'seat': Input should be greater than 0
```

</div>

## URLs and file sizes

Let's say you want to limit the size of a download to 5 MiB.

It would be a lot easier to type `5MiB` than to figure out how many bytes that is, right?

You can use Pydantic's `ByteSize` for that. And you can use `HttpUrl` to accept only HTTP and HTTPS URLs.

{* docs_src/parameter_types/index/tutorial003.py hl[2,8:9] *}

<div class="termy">

```console
$ uv run python main.py https://example.com/archive.zip 5MiB

Download up to 5242880 bytes from example.com
```

</div>

Notice that even though you passed `5MiB`, inside your function you already have the size in bytes.

And as you declared `url` as an `HttpUrl`, you can use `url.host` to get `example.com`, with autocompletion in your editor. 😎

### Other URLs

Now imagine you want to import data from an FTP server into a PostgreSQL database.

You can use `AnyUrl` to also accept URLs with other schemes, e.g. `ftp://`. And you can use `PostgresDsn` for the PostgreSQL connection string.

{* docs_src/parameter_types/index/tutorial004.py hl[2,8] *}

A PostgreSQL connection string can have several hosts. Here we just use the first one.

## IP addresses and networks

Imagine you want to check if an IP address like `192.0.2.1` is part of a network like `192.0.2.0/24`.

You can declare `address` as an `IPv4Address` and `network` as an `IPv4Network`, both from Python's [`ipaddress`](https://docs.python.org/3/library/ipaddress.html) module.

For IPv6 you can use `IPv6Address` and `IPv6Network`. And if you want to accept either IPv4 or IPv6, you can use Pydantic's `IPvAnyAddress` and `IPvAnyNetwork`.

//// tab | IPv4

{* docs_src/parameter_types/index/tutorial005.py hl[1,9] *}

////

//// tab | IPv6

{* docs_src/parameter_types/index/tutorial006.py hl[1,9] *}

////

//// tab | IPv4 or IPv6

{* docs_src/parameter_types/index/tutorial007.py hl[2,8] *}

////

Notice that in all three cases you can just check `address in network`. 😎

## Email and password

You can use Pydantic's `EmailStr` to validate an email address. Just make sure you install `email-validator` first with `uv add email-validator`.

And for the password you can use `SecretStr`.

{* docs_src/parameter_types/index/tutorial008.py hl[4,11:12,15] *}

If you accidentally print the password, you will see `**********`. And the [password prompt](../options/password.md) with `hide_input=True` hides it while the user types it.

## Bytes

You can receive `bytes` directly in your function. And if the user passes Base64-encoded data, you can use Pydantic's `Base64Bytes` to get the decoded `bytes`.

{* docs_src/parameter_types/index/tutorial009.py hl[2,8] *}

For example, `hello` encoded in Base64 is `aGVsbG8=`. So, if you pass `hello` and `aGVsbG8=`, your function receives `b"hello"` twice.

## Watch next

See more about specific types and validations in the next sections...

# SubCommand Name and Help

When adding a Typer app to another we have seen how to set the `name` to use for the command.

For example to set the command to `users`:

```Python
app.add_typer(users.app, name="users")
```

## Add a description

You can set a `description` when you add a Typer app as a subcommand.

{* docs_src/subcommands/name_help/tutorial001.py hl[6] *}

You'll see that description in the list of commands and when you run `users --help`.

<div class="termy">

```console
// Check the main help
$ uv run python main.py --help

Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  users  Manage users in the app.

// Check the help for the users command
$ uv run python main.py users --help

Usage: main.py users [OPTIONS] COMMAND [ARGS]...

  Manage users in the app.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

You can also set a [`summary`](../commands/help.md#command-description-and-summary) for the list of commands.

You can set the description in several places. Let's see which one takes priority.

## Descriptions from docstrings

### Command description

By default, `@app.command()` uses the function's name for the command name and its docstring for the description.

For example:

```Python
@app.command()
def create(item: str):
    """
    Create an item.
    """
    typer.echo(f"Creating item: {item}")
```

...will create a command `create` with the description `Create an item.`

### Description from `@app.callback()`

The same way, if you define a callback, Typer uses its docstring as the description of the subcommand.

{* docs_src/subcommands/name_help/tutorial002.py hl[9,10,11,12,13] *}

Here the description will be `Manage users in the app.`

Check it:

<div class="termy">

```console
// Check the main help
$ uv run python main.py --help

// Notice the description "Manage users in the app."
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  users  Manage users in the app.

// Check the help for the users command
$ uv run python main.py users --help

// Notice the main description: "Manage users in the app."
Usage: main.py users [OPTIONS] COMMAND [ARGS]...

  Manage users in the app.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

/// note

Before Typer 0.14.0, Typer also used the callback function's name as the command name.

///

### Description from the callback in `typer.Typer()`

If you pass a `callback` to `typer.Typer()`, Typer uses that function's docstring as the description.

This callback has the lowest priority.

Check the code:

{* docs_src/subcommands/name_help/tutorial003.py hl[6,7,8,9,12] *}

This achieves exactly the same as the previous example.

Check it:

<div class="termy">

```console
// Check the main help
$ uv run python main.py --help

// Notice the description "Manage users in the app."
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  users  Manage users in the app.

// Check the help for the users command
$ uv run python main.py users --help

// Notice the main description: "Manage users in the app."
Usage: main.py users [OPTIONS] COMMAND [ARGS]...

  Manage users in the app.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

### Override a callback set in `typer.Typer()` with `@app.callback()`

If you override the callback with `@app.callback()`, Typer uses the new callback's docstring as the description.

{* docs_src/subcommands/name_help/tutorial004.py hl[16,17,18,19,20] *}

Now the description will be `Manage users in the app.` instead of `Old callback help.`

Check it:

<div class="termy">

```console
// Check the main help
$ uv run python main.py --help

// Notice the description "Manage users in the app."
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  users  Manage users in the app.

// Check the help for the users command
$ uv run python main.py users --help

// Notice the main description: "Manage users in the app."
Usage: main.py users [OPTIONS] COMMAND [ARGS]...

  Manage users in the app.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

### Description from the callback in `app.add_typer()`

If you pass a callback to `app.add_typer()`, its docstring takes priority over the docstrings from `@sub_app.callback()` and `typer.Typer()`.

Check the code:

{* docs_src/subcommands/name_help/tutorial005.py hl[15,16,17,18,21] *}

The description will be `I have the highland! Create some users.`

Check it:

<div class="termy">

```console
// Check the main help
$ uv run python main.py --help

// Check the command new-users and its description
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  new-users  I have the highland! Create some users.

// Now check the help for the new-users command
$ uv run python main.py new-users --help

// Notice the description
Usage: main.py new-users [OPTIONS] COMMAND [ARGS]...

  I have the highland! Create some users.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

## Set the name and description

When you set `description` explicitly, it takes priority over all the callback docstrings.

### Name and description in `typer.Typer()`

You can set both `name` and `description` when you create the subcommand's `typer.Typer()` app.

{* docs_src/subcommands/name_help/tutorial006.py hl[13] *}

Here the description will be `Explicit help.` even though we still have all the callbacks from the previous examples.

Check it:

<div class="termy">

```console
// Check the main help
$ uv run python main.py --help

// Notice the command name is exp-users and the description is "Explicit help."
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  exp-users  Explicit help.

// Check the help for the exp-users command
$ uv run python main.py exp-users --help

// Notice the description
Usage: main.py exp-users [OPTIONS] COMMAND [ARGS]...

  Explicit help.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

### Description in `@app.callback()`

You can override that `description` in `@users_app.callback()`.

{* docs_src/subcommands/name_help/tutorial007.py hl[26] *}

Now the description will be `Help from callback for users.`

Check it:

<div class="termy">

```console
// Check the help
$ uv run python main.py --help

// The description is now "Help from callback for users."
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  users  Help from callback for users.

// Check the users command help
$ uv run python main.py users --help

// Notice the description
Usage: main.py users [OPTIONS] COMMAND [ARGS]...

  Help from callback for users.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

### Name and description in `app.add_typer()`

Finally, you can override both `name` and `description` in `app.add_typer()`, just like in the first example.

{* docs_src/subcommands/name_help/tutorial008.py hl[26:27] *}

Now the command name is `cake-sith-users` and the description is `Unlimited powder! Eh, users.`

Check it:

<div class="termy">

```console
// Check the help
$ uv run python main.py --help

// Notice the command name cake-sith-users and the new description "Unlimited powder! Eh, users."
Usage: main.py [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  cake-sith-users  Unlimited powder! Eh, users.

// And check the help for the command cake-sith-users
$ uv run python main.py cake-sith-users --help

// Notice the description
Usage: main.py cake-sith-users [OPTIONS] COMMAND [ARGS]...

  Unlimited powder! Eh, users.

Options:
  --help  Show this message and exit.

Commands:
  create
```

</div>

## Recap

Here's the priority for the **description**, from lowest to highest.

* Implicitly inferred from `sub_app = typer.Typer(callback=some_function)`
* Implicitly inferred from the callback function under `@sub_app.callback()`
* Implicitly inferred from `app.add_typer(sub_app, callback=some_function)`
* Explicitly set in `sub_app = typer.Typer(description="Manage users.")`
* Explicitly set in `@sub_app.callback(description="Manage users.")`
* Explicitly set in `app.add_typer(sub_app, description="Manage users.")`

You can set `summary` in the last three places, with the same priority.

And the priority to set the command's **name**, from lowest priority to highest, is:

* Explicitly set on `sub_app = typer.Typer(name="some-name")`
* Explicitly set on `app.add_typer(sub_app, name="some-name")`

So, `app.add_typer(sub_app, name="users", description="Manage users.")` always wins.

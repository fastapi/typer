# Upgrade existing Typer applications

## `= typer.Option(...)` and `= typer.Argument(...)`

Use the [existing `Annotated` guidance](../SKILL.md#use-annotated). Keep positional arguments as arguments and named options as options. In an old-style `Option`, the first positional value is the default. Inside `Annotated`, the positional strings are flag names.

| Old declaration | Updated declaration |
| --- | --- |
| `src: str = typer.Argument(...)` | `src: Annotated[str, typer.Argument()]` |
| `dest: str = typer.Argument(".")` | `dest: Annotated[str, typer.Argument()] = "."` |
| `key: str = typer.Option(..., "--api-key", "-k")` | `key: Annotated[str, typer.Option("--api-key", "-k")]` |
| `jobs: int = typer.Option(4, min=1)` | `jobs: Annotated[int, typer.Option(ge=1)] = 4` |

Keep real defaults, including `= None` for omission. Keep a `default_factory` in the marker so it still runs at invocation. Preserve positional argument order. If removing `...` leaves a required option after a defaulted argument, a keyword-only option after `*` keeps the CLI order. Check direct Python callers before changing the function signature.

## `help` and `short_help`

Suggest updating the minimum Typer version to `typer>=0.36.0` if needed. If the project needs to support older versions, keep `help` and `short_help`.

Otherwise, replace `help` with `description` in `typer.Argument()`, `typer.Option()`, `typer.Typer()`, `@app.command()`, `@app.callback()` and `app.add_typer()`. Where you used `short_help`, replace it with `summary`. Don't pass both names for the same value.

## `min` and `max`

Suggest updating the minimum Typer version to `typer>=0.33.0` if needed. If the project needs to support older versions, keep `min` and `max`.

Otherwise, replace `min` with `ge` and `max` with `le` in `typer.Argument()` and `typer.Option()`. Both bounds are still inclusive. Don't pass both names for the same bound.

## `click_type=` and validation callbacks

`typer.Option()` and `typer.Argument()` no longer accept `click_type=`. Use the parameter type and Typer's validation options for the same checks. If a callback only enforces one of these constraints, move the check into the declaration.

| Existing check | Typer declaration |
| --- | --- |
| A fixed set of strings with `click.Choice` | `fmt: Annotated[Literal["json", "csv"], typer.Option("--format", "-f")]` |
| An inclusive range from 1 to 8 | `jobs: Annotated[int, typer.Option(ge=1, le=8)] = 2` |
| An existing file with `click.Path` | `config: Annotated[Path, typer.Option(exists=True, dir_okay=False)]` |
| Two strings after a single `--set` with `click.Tuple` | `pair: Annotated[tuple[str, str], typer.Option("--set")]` |

Preserve case-insensitive matching with `case_sensitive=False` when needed. Check whether the command expects a string or a `pathlib.Path`. If it must reject `config.toml/` for an existing file, check the original text before constructing a `Path`, which drops the trailing slash. See [choices](https://typer.tiangolo.com/tutorial/parameter-types/enum/), [number ranges](https://typer.tiangolo.com/tutorial/parameter-types/number/) and [paths](https://typer.tiangolo.com/tutorial/parameter-types/path/).

For application-specific syntax such as `--build-id b-42`, prefer a `str` parameter and a plain Python conversion function. Call it at the start of the command, before any side effects. Keep CLI error handling in the command. For example, if scripts expect a message on stderr and exit code 2, use `print("--build-id must start with b-", file=sys.stderr)` and `raise typer.Exit(code=2)` for a missing prefix. See [exiting with an error](https://typer.tiangolo.com/tutorial/terminating/#exit-with-an-error).

This runs after Typer validates the other parameters and the command supplies the error text. If conversion must happen during parsing or the CLI relies on automatic parameter errors, check the [custom types](https://typer.tiangolo.com/tutorial/parameter-types/custom-types/) and [parameter callback](https://typer.tiangolo.com/tutorial/options/callback-and-context/) tutorials.

## Callbacks and Click extensions

* If a callback inspects a Click parameter to convert a value again, use the typed value Typer already supplies. Preserve any additional validation or transformation. For checks involving multiple options, pass the values to a shared function once they are all available. Moving validation into the command can change which error appears first.
* For custom completion, use `autocompletion=`. Older warnings suggested switching to `shell_complete=`, which Typer has since deprecated. Keep prefix filtering and any descriptions shown with the suggestions. See [option autocompletion](https://typer.tiangolo.com/tutorial/options-autocompletion/).
* For boolean switches, use a `bool` option and keep the original flag names. For example, `force: Annotated[bool, typer.Option("--force", "-f")] = False` takes no value after either flag. Preserve paired names such as `--accept/--reject`. See [boolean options](https://typer.tiangolo.com/tutorial/parameter-types/bool/).
* If an app extracts a Click command to combine command groups, use `app.add_typer()` to mount a Typer sub-app under the same name. If a plug-in requires Click command objects, decide whether to reimplement its behavior with documented Typer features or keep that CLI on Click. See [subcommands](https://typer.tiangolo.com/tutorial/subcommands/add-typer/) and [Click compatibility](https://typer.tiangolo.com/tutorial/click/).

## Tuple defaults and inputs that Pydantic parses differently

* When `(None, None, None)` stands for an omitted `tuple[str, int, bool]` option, Pydantic validation can reject the default before the command runs. Use `user: Annotated[tuple[str, int, bool] | None, typer.Option()] = None` and handle `user is None` before unpacking. Preserve the output and exit code for omission. A supplied `--user Morty 50 yes` still consumes three tokens. [Options with multiple values](https://typer.tiangolo.com/tutorial/multiple-values/options-with-multiple-values/).
* Pydantic accepts `--jobs 2.0` as the integer `2`, while Python's `int("2.0")` raises `ValueError`. If the CLI must reject that spelling, accept the value as `str` and convert it with `int()`. Handle `ValueError` so the CLI still reports invalid input with the expected exit code. For a tuple, change only the affected element's type.
* With Pydantic validation, a plain `datetime` accepts Unix timestamps, UTC offsets and fractional seconds. An offset can produce a timezone-aware value. To retain the old default formats, set `formats=["%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"]` on the marker. Preserve any explicit formats the CLI already accepts. [Datetime formats](https://typer.tiangolo.com/tutorial/parameter-types/datetime/).

Run the same argument lists on the old and upgraded apps. Include each positional argument in order, long and short flags, omitted defaults, missing required values and invalid input. Compare stdout, stderr and exit codes. If scripts use the first error reported, try two invalid inputs together. Review changes in help, usage and validation wording before updating snapshots. For a Typer app, use `from typer.testing import CliRunner` and `CliRunner().invoke(app, args)`. See [testing Typer apps](https://typer.tiangolo.com/tutorial/testing/) and the [release notes on Pydantic validation](https://typer.tiangolo.com/release-notes/#0290-2026-11-09).

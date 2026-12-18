import sys
from operator import not_
from pathlib import Path
from typing import Annotated

import pytest
import typer
from typer.testing import CliRunner

runner = CliRunner()


def test_annotated_constraints():
    from pydantic import AfterValidator, Field

    app = typer.Typer()

    @app.command()
    def cmd(
        limit: Annotated[
            int,
            Field(gt=0, le=20),
            typer.Option(max=10, prompt=True),
            AfterValidator(lambda value: value + 1),
        ],
    ):
        print(limit)

    result = runner.invoke(app, input="3\n")
    assert result.exit_code == 0
    assert result.stdout.endswith("4\n")

    for value, error in [("0", "greater than 0"), ("11", "less than or equal to 10")]:
        result = runner.invoke(app, ["--limit", value])
        assert result.exit_code == 2
        assert error in result.output


def test_annotated_bool_flag():
    from pydantic import AfterValidator

    app = typer.Typer()

    @app.command()
    def cmd(enabled: Annotated[bool, typer.Option(prompt=True), AfterValidator(not_)]):
        print(enabled)

    assert runner.invoke(app, ["--enabled"]).stdout == "False\n"
    assert runner.invoke(app, input="n\n").stdout.endswith("True\n")


def test_nested_annotated():
    from pydantic import PositiveInt

    app = typer.Typer()

    @app.command()
    def cmd(
        items: Annotated[list[PositiveInt], typer.Option()],
        pair: tuple[str, PositiveInt],
        limit: PositiveInt | None = None,
    ):
        print(items, pair, limit)

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "<list[int]>" in result.output
    assert "<str,int>" in result.output
    assert "<int>" in result.output

    result = runner.invoke(app, ["--items", "1", "x", "2"])
    assert result.exit_code == 0
    assert result.stdout == "[1] ('x', 2) None\n"

    for args in [
        ["--items", "1", "--items", "0", "x", "2"],
        ["--items", "1", "x", "0"],
        ["--items", "1", "x", "2", "--limit", "0"],
    ]:
        result = runner.invoke(app, args)
        assert result.exit_code == 2
        assert "greater than 0" in result.output


def test_annotated_argument_with_default():
    app = typer.Typer()

    @app.command()
    def cmd(val: Annotated[int, typer.Argument()] = 0):
        print(f"hello {val}")

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert "hello 0" in result.output

    result = runner.invoke(app, ["42"])
    assert result.exit_code == 0, result.output
    assert "hello 42" in result.output


def test_annotated_argument_in_string_type_with_default():
    app = typer.Typer()

    @app.command()
    def cmd(val: "Annotated[int, typer.Argument()]" = 0):
        print(f"hello {val}")

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert "hello 0" in result.output

    result = runner.invoke(app, ["42"])
    assert result.exit_code == 0, result.output
    assert "hello 42" in result.output


def test_annotated_argument_with_default_factory():
    app = typer.Typer()

    def make_string():
        return "I made it"

    @app.command()
    def cmd(val: Annotated[str, typer.Argument(default_factory=make_string)]):
        print(val)

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert "I made it" in result.output

    result = runner.invoke(app, ["overridden"])
    assert result.exit_code == 0, result.output
    assert "overridden" in result.output


def test_annotated_option_with_argname_doesnt_mutate_multiple_calls():
    app = typer.Typer()

    @app.command()
    def cmd(force: Annotated[bool, typer.Option("--force")] = False):
        if force:
            print("Forcing operation")
        else:
            print("Not forcing")

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert "Not forcing" in result.output

    result = runner.invoke(app, ["--force"])
    assert result.exit_code == 0, result.output
    assert "Forcing operation" in result.output


def test_annotated_custom_path():
    app = typer.Typer()

    class CustomPath(Path):
        # Subclassing Path was not fully supported before 3.12
        # https://docs.python.org/3.12/whatsnew/3.12.html
        if sys.version_info < (3, 12):
            _flavour = type(Path())._flavour

    @app.command()
    def custom_parser(
        my_path: Annotated[CustomPath, typer.Argument(parser=CustomPath)],
    ):
        assert isinstance(my_path, CustomPath)

    result = runner.invoke(app, "/some/quirky/path/implementation")
    assert result.exit_code == 0


def test_annotated_option_invalid():
    app = typer.Typer()

    @app.command()
    def cmd(value: Annotated[str, typer.Option(..., "foo-bar")]):
        print(value)  # pragma: no cover

    with pytest.raises(ValueError, match="Invalid start character for option"):
        runner.invoke(app, ["--help"], catch_exceptions=False)

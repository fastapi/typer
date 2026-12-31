import sys
from decimal import Decimal
from operator import not_
from pathlib import Path
from typing import Annotated

import pytest
import typer
from typer.testing import CliRunner

runner = CliRunner()


@pytest.mark.parametrize("number_type", [int, Decimal])
def test_annotated_constraints(number_type):
    from pydantic import AfterValidator, Field

    app = typer.Typer()

    @app.command()
    def cmd(
        limit: Annotated[
            number_type,
            Field(gt=0, le=20),
            typer.Option(le=10, prompt=True),
            AfterValidator(lambda value: value + 1),
        ],
    ):
        print(limit)

    result = runner.invoke(app, input="10\n")
    assert result.exit_code == 0
    assert result.stdout.endswith("11\n")

    for value, error in [("0", "greater than 0"), ("11", "less than or equal to 10")]:
        result = runner.invoke(app, ["--limit", value])
        assert result.exit_code == 2
        assert error in result.output


@pytest.mark.parametrize(
    ("argument", "cli_value", "expected"),
    [
        (typer.Argument(), "1.23", "1.23"),
        (typer.Argument(le=10, clamp=True), "11.234", "10"),
        (typer.Argument(parser=lambda s: Decimal(s.lstrip("$"))), "$2.50", "2.50"),
        (
            typer.Argument(
                parser=lambda s: Decimal(s.lstrip("$")), le=10.1, clamp=True
            ),
            "$11.234",
            "10.1",
        ),
    ],
)
def test_annotated_decimal_constraints(argument, cli_value, expected):
    from pydantic import Field

    app = typer.Typer()

    @app.command()
    def cmd(price: Annotated[Decimal, Field(gt=0, decimal_places=2), argument]):
        assert isinstance(price, Decimal)
        assert price == Decimal(expected)

    result = runner.invoke(app, [cli_value])
    assert result.exit_code == 0

    for value, error in [
        ("0", "greater than 0"),
        ("1.234", "2 decimal places"),
        ("NaN", "finite number"),
    ]:
        result = runner.invoke(app, [value])
        assert result.exit_code == 2
        assert error in result.output


def test_annotated_decimal_exclusive_bound():
    from pydantic import Field

    app = typer.Typer()

    @app.command()
    def cmd(price: Annotated[Decimal, Field(lt=1), typer.Argument(lt=0.1)]):
        print(price)

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "x<0.1" in result.output

    result = runner.invoke(app, ["0.09"])
    assert result.exit_code == 0
    assert result.stdout == "0.09\n"

    result = runner.invoke(app, ["0.1"])
    assert result.exit_code == 2
    assert "less than 0.1" in result.output


def test_annotated_decimal_before_validator():
    from pydantic import BeforeValidator, Field

    app = typer.Typer()

    @app.command()
    def cmd(
        price: Annotated[
            Decimal,
            Field(decimal_places=2),
            BeforeValidator(lambda value: value.replace(",", ".")),
            typer.Argument(le=10, clamp=True),
        ],
    ):
        assert price == Decimal("1.23")

    result = runner.invoke(app, ["1,23"])
    assert result.exit_code == 0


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


def test_string_constraints_with_validators():
    from pydantic import AfterValidator, BeforeValidator, StringConstraints

    app = typer.Typer()

    @app.command()
    def main(
        name: Annotated[
            str,
            BeforeValidator(str.lower),
            StringConstraints(strip_whitespace=True),
            typer.Argument(min_length=3, max_length=4, pattern="^[a-z]+$"),
            AfterValidator(str.upper),
        ],
    ):
        print(name)

    result = runner.invoke(app, [" RICK "])
    assert result.exit_code == 0
    assert result.stdout == "RICK\n"

    for value, error in [(" A ", "at least 3 characters"), ("R2D2", "match pattern")]:
        result = runner.invoke(app, [value])
        assert result.exit_code == 2
        assert error in result.output


@pytest.mark.parametrize("parser", [None, str.strip])
def test_string_fields(parser):
    from pydantic import Field

    Username = Annotated[str, Field(min_length=3, pattern="^[a-z]")]
    app = typer.Typer()

    @app.command()
    def main(
        name: Annotated[
            Username,
            Field(min_length=1, pattern="[0-9]$"),
            typer.Argument(parser=parser),
        ],
    ):
        print(name)

    assert runner.invoke(app, ["rick1"]).exit_code == 0
    for value in ["a1", "123", "rick"]:
        assert runner.invoke(app, [value]).exit_code == 2


def test_set_constraints():
    from pydantic import Field, PositiveInt

    app = typer.Typer()

    @app.command()
    def main(numbers: Annotated[set[PositiveInt], Field(min_length=2)]):
        assert numbers == {1, 2}

    assert runner.invoke(app, ["1", "2"]).exit_code == 0
    for args, error in [(["0", "1"], "greater than 0"), (["1", "1"], "at least 2")]:
        result = runner.invoke(app, args)
        assert result.exit_code == 2
        assert error in result.output


@pytest.mark.parametrize(("field_min", "option_min"), [(1, 2), (2, 1)])
def test_collection_length_with_field(field_min, option_min):
    from pydantic import Field

    app = typer.Typer()

    @app.command()
    def main(
        user: Annotated[
            list[str], Field(min_length=field_min), typer.Option(min_length=option_min)
        ],
    ):
        pass  # pragma: no cover

    result = runner.invoke(app, ["--user", "Rick"])
    assert result.exit_code == 2
    assert "at least 2" in result.output


def test_collection_length_and_item_bounds():
    app = typer.Typer(rich_markup_mode=None)

    @app.command()
    def main(numbers: Annotated[set[int], typer.Argument(gt=0, max_length=2)]):
        assert numbers == {1, 2}

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "x>0" in result.output
    assert "len(x)<=2" in result.output

    assert runner.invoke(app, ["1", "2", "2"]).exit_code == 0
    for args, error in [(["0"], "greater than 0"), (["1", "2", "3"], "at most 2")]:
        result = runner.invoke(app, args)
        assert result.exit_code == 2
        assert error in result.output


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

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
            typer.Option(max=10, prompt=True),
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
        (typer.Argument(max=10, clamp=True), "11.234", "10"),
        (typer.Argument(parser=lambda s: Decimal(s.lstrip("$"))), "$2.50", "2.50"),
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

    for value, error in [("0", "greater than 0"), ("1.234", "2 decimal places")]:
        result = runner.invoke(app, [value])
        assert result.exit_code == 2
        assert error in result.output


def test_annotated_decimal_before_validator():
    from pydantic import BeforeValidator, Field

    app = typer.Typer()

    @app.command()
    def cmd(
        price: Annotated[
            Decimal,
            Field(decimal_places=2),
            BeforeValidator(lambda value: value.replace(",", ".")),
            typer.Argument(max=10, clamp=True),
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


def test_parser_int_range_and_clamp():
    app = typer.Typer()

    @app.command()
    def cmd(
        bounded: Annotated[
            int, typer.Option(parser=lambda s: int(s, 0), min=10, max=100)
        ] = "0x20",
        clamped: Annotated[
            int, typer.Option(parser=lambda s: int(s, 0), min=10, max=100, clamp=True)
        ] = "0xff",
    ):
        print(f"{bounded},{clamped}")

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert result.stdout == "32,100\n"

    result = runner.invoke(app, ["--bounded", "0x2a", "--clamped", "0x05"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "42,10\n"

    for bad_val in ["0x05", "0xff"]:
        result = runner.invoke(app, ["--bounded", bad_val])
        assert result.exit_code == 2


def test_parser_float_range_and_clamp():
    app = typer.Typer()

    @app.command()
    def cmd(
        bounded: Annotated[
            float, typer.Option(parser=lambda s: float(s.rstrip("%")), min=0.0, max=1.0)
        ] = "0.5%",
        clamped: Annotated[
            float,
            typer.Option(
                parser=lambda s: float(s.rstrip("%")), min=0.0, max=1.0, clamp=True
            ),
        ] = "0.5%",
    ):
        print(f"{bounded},{clamped}")

    result = runner.invoke(app, ["--bounded", "0.25%", "--clamped", "2.5%"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "0.25,1.0\n"

    result = runner.invoke(app, ["--clamped", "-0.5%"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "0.5,0.0\n"

    result = runner.invoke(app, ["--bounded", "2.5%"])
    assert result.exit_code == 2


def test_parser_decimal_range_clamp_and_field_constraints():
    from pydantic import Field

    app = typer.Typer()

    @app.command()
    def cmd(
        price: Annotated[
            Decimal,
            Field(gt=0, decimal_places=2),
            typer.Option(parser=lambda s: Decimal(s.lstrip("$")), min=1, max=10),
        ] = "$2.50",
        clamped_price: Annotated[
            Decimal,
            Field(gt=0, decimal_places=2),
            typer.Option(
                parser=lambda s: Decimal(s.lstrip("$")), min=1, max=10, clamp=True
            ),
        ] = "$2.50",
    ):
        assert isinstance(price, Decimal)
        assert isinstance(clamped_price, Decimal)
        print(f"{price},{clamped_price}")

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert result.stdout == "2.50,2.50\n"

    result = runner.invoke(app, ["--price", "$2.50", "--clamped-price", "$25.00"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "2.50,10\n"

    result = runner.invoke(app, ["--clamped-price", "$0.50"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "2.50,1\n"

    for bad_val in ["$0.50", "$25.00", "$2.505"]:
        result = runner.invoke(app, ["--price", bad_val])
        assert result.exit_code == 2


def test_parser_decimal_clamp_preserves_all_field_constraints():
    from pydantic import Field

    app = typer.Typer()

    @app.command()
    def cmd(
        gt_and_places: Annotated[
            Decimal,
            Field(gt=0, decimal_places=1, max_digits=4),
            typer.Option(
                parser=lambda s: Decimal(s.lstrip("$")), min=-10, max=100, clamp=True
            ),
        ],
        digits_only: Annotated[
            Decimal,
            Field(max_digits=3),
            typer.Option(
                parser=lambda s: Decimal(s.lstrip("$")), min=1, max=100, clamp=True
            ),
        ] = "$1.0",
        ge_lt_le: Annotated[
            Decimal,
            Field(ge=2, lt=10, le=8),
            typer.Option(
                parser=lambda s: Decimal(s.lstrip("$")), min=1, max=10, clamp=True
            ),
        ] = "$2.50",
    ):
        print(f"{gt_and_places},{digits_only},{ge_lt_le}")

    result = runner.invoke(
        app,
        ["--gt-and-places", "$150.00", "--digits-only", "$12.3", "--ge-lt-le", "$5.00"],
    )
    assert result.exit_code == 0, result.output
    assert result.stdout == "100,12.3,5.00\n"

    # Clamps to -10, then fails Field(gt=0)
    assert runner.invoke(app, ["--gt-and-places", "$-20.00"]).exit_code == 2
    # In range [-10, 100], fails Field(decimal_places=1)
    assert runner.invoke(app, ["--gt-and-places", "$2.55"]).exit_code == 2
    # In range [1, 100], fails Field(max_digits=3)
    assert (
        runner.invoke(
            app, ["--gt-and-places", "$1.0", "--digits-only", "$12.34"]
        ).exit_code
        == 2
    )

    # Clamps to 1, then fails Field(ge=2)
    assert (
        runner.invoke(app, ["--gt-and-places", "$1.0", "--ge-lt-le", "$0.50"]).exit_code
        == 2
    )
    # Clamps to 10, then fails Field(lt=10) / Field(le=8)
    assert (
        runner.invoke(
            app, ["--gt-and-places", "$1.0", "--ge-lt-le", "$25.00"]
        ).exit_code
        == 2
    )


def test_parser_numeric_clamp_without_bounds():
    app = typer.Typer()

    @app.command()
    def cmd(
        value: Annotated[int, typer.Option(parser=lambda s: int(s, 0), clamp=True)],
    ):
        print(value)

    result = runner.invoke(app, ["--value", "0x2a"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "42\n"


@pytest.mark.parametrize("clamp", [False, True])
def test_parser_invalid_output_with_range(clamp):
    app = typer.Typer()

    @app.command()
    def cmd(
        value: Annotated[
            int, typer.Argument(parser=lambda s: s, min=1, max=10, clamp=clamp)
        ],
    ):
        print(value)  # pragma: no cover

    result = runner.invoke(app, ["not-a-number"])
    assert result.exit_code == 2


def test_parser_custom_non_numeric_class():
    class CustomBox:
        def __init__(self, value: str) -> None:
            self.value = value

    app = typer.Typer()

    @app.command()
    def cmd(
        box: Annotated[CustomBox, typer.Option(parser=CustomBox)] = "init",
    ):
        assert isinstance(box, CustomBox)
        print(box.value)

    result = runner.invoke(app, ["--box", "hello"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "hello\n"

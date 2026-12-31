from inspect import signature
from typing import Annotated, get_overloads, get_type_hints

import pytest
import typer
import typer.core
from typer.testing import CliRunner

from tests.utils import needs_rich

runner = CliRunner()


def test_deprecation():
    app = typer.Typer()

    def add_command():
        @app.command()
        def cmd(
            opt: float | None = typer.Option(
                3.14,
                is_flag=True,
                flag_value="42",
                help="Some wonderful number",
            ),
        ): ...  # pragma: no cover

    with pytest.warns(
        match="The 'is_flag' and 'flag_value' parameters are not supported by Typer"
    ):
        add_command()


@pytest.mark.parametrize("param", [typer.Argument, typer.Option])
def test_parameter_overloads(param):
    def parameters(func):
        hints = get_type_hints(func)
        return [
            p.replace(annotation=hints[p.name])
            for p in signature(func).parameters.values()
        ]

    current, legacy = get_overloads(param)
    assert not hasattr(current, "__deprecated__")
    assert legacy.__deprecated__
    params = parameters(param)
    assert parameters(legacy) == params
    assert parameters(current) == [p for p in params if p.name not in {"min", "max"}]


@pytest.mark.parametrize(
    "option",
    [
        typer.Option(min=0, max=10, clamp=True),
        typer.Option(min=0, le=10, clamp=True),
        typer.Option(ge=0, max=10, clamp=True),
    ],
)
def test_deprecated_number_bounds(option):
    app = typer.Typer()

    @app.command()
    def main(
        value: Annotated[int, typer.Argument(min=0, max=10, clamp=True)],
        numbers: Annotated[list[int], option],
    ):
        print(value, numbers)

    result = runner.invoke(app, ["11", "--numbers", "-1", "--numbers", "11"])
    assert result.exit_code == 0
    assert result.output == "10 [0, 10]\n"


@pytest.mark.parametrize(
    ("use_rich", "expected"),
    [
        pytest.param(False, "(DEPRECATED)"),
        pytest.param(True, "(deprecated)", marks=needs_rich),
    ],
)
def test_add_typer_keeps_sub_app_deprecated(
    monkeypatch: pytest.MonkeyPatch, use_rich: bool, expected: str
) -> None:
    """A sub-app that marks itself deprecated stays deprecated once added.

    ``add_typer()`` has to leave its own ``deprecated`` default as a
    ``Default()`` placeholder, otherwise it reads as an explicit argument and
    overrides the value the sub-app set on itself.
    """
    monkeypatch.setattr(typer.core, "HAS_RICH", use_rich)

    app = typer.Typer()
    sub_app = typer.Typer(deprecated=True)

    @sub_app.command()
    def sub_command() -> None:
        """Sub command."""  # pragma: no cover

    app.add_typer(sub_app, name="sub")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert expected in result.output

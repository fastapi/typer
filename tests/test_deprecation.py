from inspect import signature
from typing import Annotated, get_overloads, get_type_hints

import pytest
import typer
from typer.models import DefaultPlaceholder
from typer.testing import CliRunner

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
                description="Some wonderful number",
            ),
        ): ...  # pragma: no cover

    with pytest.warns(
        match="The 'is_flag' and 'flag_value' parameters are not supported by Typer"
    ):
        add_command()


@pytest.mark.parametrize(
    ("func", "deprecated"),
    [
        (typer.Argument, {"help", "min", "max"}),
        (typer.Option, {"help", "min", "max"}),
        (typer.Typer.__init__, {"help", "short_help"}),
        (typer.Typer.command, {"help", "short_help"}),
        (typer.Typer.callback, {"help", "short_help"}),
        (typer.Typer.add_typer, {"help", "short_help"}),
    ],
)
def test_parameter_overloads(func, deprecated):
    def parameters(func):
        hints = get_type_hints(func)
        return [
            p.replace(
                annotation=hints.get(p.name, p.annotation),
                default=p.default.value
                if isinstance(p.default, DefaultPlaceholder)
                else p.default,
            )
            for p in signature(func).parameters.values()
        ]

    current, legacy = get_overloads(func)
    assert not hasattr(current, "__deprecated__")
    assert legacy.__deprecated__
    params = parameters(func)
    assert parameters(legacy) == params
    assert parameters(current) == [p for p in params if p.name not in deprecated]


def test_deprecated_help():
    app = typer.Typer()

    @app.command()
    def main(
        name: Annotated[str, typer.Argument(help="Who to greet")],
        formal: Annotated[bool, typer.Option(help="Say hi formally")] = False,
    ):
        pass  # pragma: no cover

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Who to greet" in result.output
    assert "Say hi formally" in result.output


@pytest.mark.parametrize(
    ("app_kwargs", "callback_kwargs", "group_kwargs", "expected"),
    [
        ({"summary": "App"}, {}, {}, "App"),
        ({"short_help": "App"}, {}, {}, "App"),
        ({"summary": "App"}, {"short_help": "Callback"}, {}, "Callback"),
        ({"short_help": "App"}, {"summary": "Callback"}, {}, "Callback"),
        ({}, {"summary": "Callback"}, {"short_help": "Group"}, "Group"),
        ({}, {"short_help": "Callback"}, {"summary": "Group"}, "Group"),
        ({"summary": "App"}, {}, {"summary": None}, "Manage users"),
    ],
)
def test_subcommand_summary(app_kwargs, callback_kwargs, group_kwargs, expected):
    app = typer.Typer()
    users = typer.Typer(help="Manage users", **app_kwargs)

    @users.callback(**callback_kwargs)
    def main():
        pass  # pragma: no cover

    app.add_typer(users, name="users", **group_kwargs)
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert expected in result.output


def test_subcommand_description_override():
    app = typer.Typer()
    users = typer.Typer(description="Manage users")

    @users.callback(help="Callback description")
    def main():
        """Callback docstring."""

    app.add_typer(users, name="users")
    app.add_typer(users, name="guests", description=None)
    app.add_typer(users, name="admins", help="Manage admins")

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Callback description" in result.output
    assert "Manage admins" in result.output

    result = runner.invoke(app, ["guests", "--help"])
    assert result.exit_code == 0
    assert "Callback description" not in result.output
    assert "Callback docstring" not in result.output
    assert "Manage users" not in result.output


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

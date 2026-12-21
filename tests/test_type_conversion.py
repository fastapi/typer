import os
import sys
from datetime import datetime
from enum import Enum
from pathlib import Path
from types import SimpleNamespace
from typing import Annotated, Any, Literal, get_args, get_origin

import pytest
import typer
from typer import _click, _param_types
from typer.core import _TyperParameter
from typer.testing import CliRunner

from tests.utils import needs_linux, needs_windows

runner = CliRunner()


def test_optional():
    app = typer.Typer()

    @app.command()
    def opt(user: str | None = None):
        if user:
            print(f"User: {user}")
        else:
            print("No user")

    result = runner.invoke(app)
    assert result.exit_code == 0
    assert "No user" in result.output

    result = runner.invoke(app, ["--user", "Camila"])
    assert result.exit_code == 0
    assert "User: Camila" in result.output


def test_union_type_optional():
    app = typer.Typer()

    @app.command()
    def opt(user: str | None = None):
        if user:
            print(f"User: {user}")
        else:
            print("No user")

    result = runner.invoke(app)
    assert result.exit_code == 0
    assert "No user" in result.output

    result = runner.invoke(app, ["--user", "Camila"])
    assert result.exit_code == 0
    assert "User: Camila" in result.output


def test_optional_tuple():
    app = typer.Typer()

    @app.command()
    def opt(number: tuple[int, int] | None = None):
        if number:
            print(f"Number: {number}")
        else:
            print("No number")

    result = runner.invoke(app)
    assert result.exit_code == 0
    assert "No number" in result.output

    result = runner.invoke(app, ["--number", "4", "2"])
    assert result.exit_code == 0
    assert "Number: (4, 2)" in result.output


def test_no_type():
    app = typer.Typer()

    @app.command()
    def no_type(user):
        print(f"User: {user}")

    result = runner.invoke(app, ["Camila"])
    assert result.exit_code == 0
    assert "User: Camila" in result.output


class SomeEnum(Enum):
    ONE = "one"
    TWO = "two"
    THREE = "three"


@pytest.mark.parametrize(
    "type_annotation",
    [list[Path], list[SomeEnum], list[str]],
)
def test_list_parameters_convert_to_lists(type_annotation):
    # Lists containing objects that are converted by Click (i.e. not Path or Enum)
    # should not be inadvertently converted to tuples
    expected_element_type = type_annotation.__args__[0]
    app = typer.Typer()

    @app.command()
    def list_conversion(container: type_annotation):
        assert isinstance(container, list)
        for element in container:
            assert isinstance(element, expected_element_type)

    result = runner.invoke(app, ["one", "two", "three"])
    assert result.exit_code == 0


def test_list_scalar_default_map() -> None:
    app = typer.Typer(context_settings={"default_map": {"nums": 7}})

    @app.command()
    def main(nums: list[int] = typer.Option([])):
        print(nums)

    result = runner.invoke(app, [])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "[7]"


def test_list_requires_single_type() -> None:
    app = typer.Typer()

    @app.command()
    def main(items: list[str, int]):
        print(items)  # pragma: no cover

    with pytest.raises(ValueError, match="Expected one list item type"):
        runner.invoke(app, ["hello", "342"])


@pytest.mark.parametrize(
    "type_annotation",
    [
        tuple[str, str],
        tuple[str, Path],
        tuple[Path, Path],
        tuple[str, SomeEnum],
        tuple[SomeEnum, SomeEnum],
    ],
)
def test_tuple_parameter_elements_are_converted_recursively(type_annotation):
    # Tuple elements that aren't converted by Click (i.e. Path or Enum)
    # should be recursively converted by Typer
    expected_element_types = type_annotation.__args__
    app = typer.Typer()

    @app.command()
    def tuple_recursive_conversion(container: type_annotation):
        assert isinstance(container, tuple)
        for element, expected_type in zip(
            container, expected_element_types, strict=True
        ):
            assert isinstance(element, expected_type)

    result = runner.invoke(app, ["one", "two"])
    assert result.exit_code == 0


def test_tuple_wrong_arity():
    app = typer.Typer()

    @app.command()
    def tuple_arity(value: tuple[str, str] = typer.Option(...)):
        print(value)  # pragma: no cover

    result = runner.invoke(app, [], default_map={"value": ("only-one",)})
    assert result.exit_code == 2
    assert "2 values are required, but 1 given." in result.output


def test_tuple_rejects_non_sequence(monkeypatch):
    app = typer.Typer(context_settings={"default_map": {"pair": "not_a_tuple"}})

    @app.command()
    def main(pair: tuple[str, str] = ("a", "b")):
        print(pair)  # pragma: no cover

    result = runner.invoke(app, [])
    assert result.exit_code == 2
    assert "value is not a valid tuple" in result.output


def test_custom_parse():
    app = typer.Typer()

    @app.command()
    def custom_parser(
        hex_value: int = typer.Argument(None, parser=lambda x: int(x, 0)),
    ):
        assert hex_value == 0x56

    result = runner.invoke(app, ["0x56"])
    assert result.exit_code == 0


def test_custom_parse_value_error():
    app = typer.Typer()

    @app.command()
    def custom_parser(
        hex_value: int = typer.Argument(None, parser=lambda x: int(x, 0)),
    ):
        print(hex_value)  # pragma: no cover

    result = runner.invoke(app, ["not-a-hex"])
    assert result.exit_code == 2
    assert "Invalid value" in result.output
    assert "invalid literal for int()" in result.output


def test_custom_parser_hex():
    app = typer.Typer()

    @app.command()
    def custom_parser_hex(
        hex_value: int = typer.Argument(None, parser=lambda x: int(x, 0)),
    ):
        assert hex_value == 0x56

    result = runner.invoke(app, ["0x56"])
    assert result.exit_code == 0


@pytest.mark.parametrize(
    ("cli_value", "expected"),
    [
        ("true", True),
        ("false", False),
        ("yes", True),
        ("no", False),
        ("1", True),
        ("0", False),
        ("on", True),
        ("off", False),
        ("t", True),
        ("f", False),
        ("y", True),
        ("n", False),
        ("", False),
        (" true ", True),
        (" FALSE ", False),
        ("TRUE", True),
        ("No", False),
    ],
)
def test_bool_convert_valid(cli_value: str, expected: bool) -> None:
    app = typer.Typer()

    @app.command()
    def main(
        value_1: bool,
        value_2: bool = typer.Option(not expected, envvar="MY_TYPER_BOOL"),
    ):
        print(f"value 1 {value_1}")
        print(f"value 2 {value_2}")

    expected_2 = expected
    # An empty env var counts as unset, so value_2 falls back to its default (True)
    if cli_value == "":
        expected_2 = True

    result = runner.invoke(app, [cli_value], env={"MY_TYPER_BOOL": cli_value})
    assert result.exit_code == 0, result.output
    assert f"value 1 {expected}" in result.output
    assert f"value 2 {expected_2}" in result.output


def test_bool_convert_invalid():
    app = typer.Typer()

    @app.command()
    def main(value: bool):
        print(value)  # pragma: no cover

    result = runner.invoke(app, ["maybe"])
    assert result.exit_code == 2
    assert "Input should be a valid boolean" in result.output


def test_bool_convert_invalid_envvar():
    app = typer.Typer()

    @app.command()
    def main(value: bool = typer.Option(False, envvar="MY_TYPER_BOOL")):
        print(value)  # pragma: no cover

    result = runner.invoke(app, [], env={"MY_TYPER_BOOL": "maybe"})
    assert result.exit_code == 2
    assert "valid boolean, unable to interpret input" in result.output


@pytest.mark.parametrize(
    ("default_value", "expected"),
    [("yes", True), ("off", False)],
)
def test_bool_option_default_map_string(default_value: str, expected: bool) -> None:
    app = typer.Typer()

    @app.command()
    def main(value: bool = not expected):
        print(f"value {value}")

    result = runner.invoke(app, [], default_map={"value": default_value})
    assert result.exit_code == 0, result.output
    assert f"value {expected}" in result.output


@pytest.mark.parametrize(
    ("arg_enc", "system_enc", "raw_value", "expected_output"),
    [
        pytest.param("latin-1", "utf-8", b"\xff", "ÿ"),
        pytest.param("ascii", "latin-1", b"\xff", "ÿ"),
        pytest.param("ascii", "utf-16", b"\xff", "�"),
        pytest.param("ascii", "ascii", b"\xff", "�"),
    ],
)
def test_string_param_type_converts_bytes(
    monkeypatch: pytest.MonkeyPatch,
    arg_enc: str,
    system_enc: str,
    raw_value: bytes,
    expected_output: str,
):
    app = typer.Typer()

    @app.command()
    def show(name: str = typer.Option(...)):
        print(name)

    monkeypatch.setattr(_click._compat, "_get_argv_encoding", lambda: arg_enc)
    monkeypatch.setattr(sys, "getfilesystemencoding", lambda: system_enc)

    result = runner.invoke(app, [], default_map={"name": raw_value})
    assert result.exit_code == 0
    assert expected_output in result.output


@pytest.mark.parametrize("path_type", [str, bytes, Path])
def test_path_coerced(path_type) -> None:
    # Ensure coerce_path_result works correctly
    app = typer.Typer()

    @app.command()
    def show(path: Any = typer.Option(..., path_type=path_type)):
        print(path)

    result = runner.invoke(app, ["--path", "dir/my_awesome_file.txt"])
    assert result.exit_code == 0
    assert "my_awesome_file" in result.output


@pytest.mark.parametrize(
    "annotation",
    [
        Path,
        Any,
        pytest.param(str, marks=pytest.mark.xfail(strict=True)),
    ],
)
def test_path_resolves(tmp_path: Path, annotation: Any) -> None:
    app = typer.Typer()
    values: list[Any] = []

    @app.command()
    def main(loc: annotation = typer.Option(..., resolve_path=True)):
        values.append(loc)

    file = tmp_path / "file.txt"
    file.write_text("x", encoding="utf-8")
    non_canonical = str(tmp_path / "first_dir" / "second_dir" / ".." / "file.txt")

    result = runner.invoke(app, ["--loc", non_canonical])

    assert result.exit_code == 0
    value = str(values[0])
    assert ".." not in value
    assert "second_dir" not in value
    assert str(tmp_path / "first_dir" / "file.txt") in value


def test_path_coerced_from_default_map_path_object() -> None:
    app = typer.Typer()

    @app.command()
    def show(path: Path = typer.Option(..., path_type=Path)):
        print(path)

    path_obj = Path("dir/my_awesome_file.txt")
    result = runner.invoke(app, [], default_map={"path": path_obj})
    assert result.exit_code == 0, result.output
    assert "my_awesome_file" in result.output


def test_path_coerce_invalid_pathlike_default_map() -> None:
    class BadPathLike:
        def __fspath__(self) -> object:
            return 123  # pragma: no cover

    app = typer.Typer()

    @app.command()
    def show(path: Path = typer.Option(..., path_type=Path)):
        print(path)  # pragma: no cover

    result = runner.invoke(app, [], default_map={"path": BadPathLike()})
    assert result.exit_code == 2
    assert "Invalid value for '--path'" in result.output


@pytest.mark.parametrize(
    ("create_file", "option_kwargs", "deny_mode", "expected_error"),
    [
        (True, {"file_okay": False, "dir_okay": True}, None, "is a file"),
        (False, {"file_okay": True, "dir_okay": False}, None, "is a directory"),
        (True, {"readable": True}, os.R_OK, "is not readable"),
        (True, {"readable": False, "writable": True}, os.W_OK, "is not writable"),
    ],
)
def test_path_convert_failures(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    create_file: bool,
    option_kwargs: dict[str, bool],
    deny_mode: int | None,
    expected_error: str,
) -> None:
    app = typer.Typer()

    @app.command()
    def show(path: Path = typer.Option(..., **option_kwargs)):
        print(path)  # pragma: no cover

    if deny_mode is not None:
        original_access = os.access

        def fake_access(path: str, mode: int) -> bool:
            if mode == deny_mode:
                return False
            return original_access(path, mode)  # pragma: no cover

        monkeypatch.setattr(_param_types.os, "access", fake_access)

    path = tmp_path / "some_path"
    if create_file:
        path.write_text("hello")
    else:
        path.mkdir()
    result = runner.invoke(app, ["--path", str(path)])

    assert result.exit_code != 0
    assert expected_error in result.output


@pytest.mark.parametrize(
    ("default", "expected_annotation"),
    [
        (42, int),
        (0.5, float),
        ("morty", str),
        (False, bool),
        ("False", str),
        ((1, "x"), tuple[int, str]),
        ([], str),
        ([1], int),
        ([[1, "x"]], tuple[int, str]),
    ],
)
def test_default_infers_param_type(
    default: Any,
    expected_annotation: Any,
) -> None:
    app = typer.Typer()

    @app.command()
    def cmd(val=default):
        pass  # pragma: no cover

    param = next(p for p in typer.main.get_command(app).params if p.name == "val")
    assert isinstance(param, _TyperParameter)
    assert param.get_runtime_param() is not None
    if get_origin(expected_annotation) is tuple:
        assert get_origin(param.get_runtime_param().annotation) is tuple
        assert get_args(param.get_runtime_param().annotation) == get_args(
            expected_annotation
        )
    else:
        assert param.get_runtime_param().annotation is expected_annotation


@pytest.mark.parametrize(
    ("default", "expected_annotation"),
    [
        (42, int),
        (0.5, float),
        ("morty", str),
        (False, bool),
        ("False", str),
    ],
)
def test_default_infers_param_type_invoke(
    default: Any,
    expected_annotation: Any,
) -> None:
    app = typer.Typer()
    seen: dict[str, Any] = {}

    @app.command()
    def cmd(val=default):
        seen["val"] = val

    result = runner.invoke(app)
    assert result.exit_code == 0, result.output
    assert seen["val"] == default
    assert type(seen["val"]) is expected_annotation


def test_int_rejects_float_default() -> None:
    app = typer.Typer()

    @app.command()
    def main(age: int = typer.Option(15.3)):
        typer.echo(age)

    result = runner.invoke(app, ["--age", "42"])
    assert "42" in result.stdout

    # Pydantic validation rejects floats as int instead of converting int(15.3) to 15
    result = runner.invoke(app)
    assert result.exit_code != 0
    assert "Input should be a valid integer" in result.stderr


@pytest.mark.parametrize(
    ("platform_case", "stdin_encoding", "filesystem_encoding"),
    [
        pytest.param("windows", None, "utf-8", marks=needs_windows),
        pytest.param("linux", "latin-1", "utf-8", marks=needs_linux),
        pytest.param("linux", None, "latin-1", marks=needs_linux),
    ],
)
def test_argv_encoding(
    monkeypatch: pytest.MonkeyPatch,
    platform_case: str,
    stdin_encoding: str | None,
    filesystem_encoding: str,
) -> None:
    app = typer.Typer()

    @app.command()
    def show(name: str = typer.Option(...)):
        print(name)

    if platform_case == "windows":
        import locale

        monkeypatch.setattr(locale, "getpreferredencoding", lambda: "latin-1")
    else:
        argv_encoding = stdin_encoding or filesystem_encoding
        monkeypatch.setattr(_click._compat, "_get_argv_encoding", lambda: argv_encoding)
        monkeypatch.setattr(sys, "getfilesystemencoding", lambda: filesystem_encoding)

    result = runner.invoke(app, [], default_map={"name": b"\xff"})
    assert result.exit_code == 0
    assert "ÿ" in result.output


@pytest.mark.parametrize(
    ("stdin_encoding", "filesystem_encoding", "expected_encoding"),
    [
        pytest.param("latin-1", "utf-8", "latin-1", marks=needs_linux),
        pytest.param(None, "latin-1", "latin-1", marks=needs_linux),
    ],
)
def test_argv_encoding_fallback(
    monkeypatch: pytest.MonkeyPatch,
    stdin_encoding: str | None,
    filesystem_encoding: str,
    expected_encoding: str,
) -> None:
    monkeypatch.setattr(
        _click._compat.sys,
        "stdin",
        SimpleNamespace(encoding=stdin_encoding),
    )
    monkeypatch.setattr(
        _click._compat.sys,
        "getfilesystemencoding",
        lambda: filesystem_encoding,
    )
    assert _click._compat._get_argv_encoding() == expected_encoding


@pytest.mark.parametrize(
    ("parameter", "expected_metavar"),
    [
        pytest.param(Annotated[str, typer.Option(...)], "<str>"),
        pytest.param(Annotated[str, typer.Argument(...)], "<str>"),
        pytest.param(Annotated[int, typer.Option(...)], "<int>"),
        pytest.param(Annotated[int, typer.Argument(...)], "<int>"),
        pytest.param(Annotated[float, typer.Option(...)], "<float>"),
        pytest.param(
            Annotated[float, typer.Option(..., min=0.666, max=3.42)], "<float range>"
        ),
        pytest.param(Annotated[bytes, typer.Option(...)], "<bytes>"),
        pytest.param(Annotated[list[str], typer.Option(...)], "<list[str]>"),
        pytest.param(Annotated[tuple[str, int], typer.Option(...)], "<str,int>..."),
        pytest.param(Annotated[tuple[Path, str], typer.Option(...)], "<Path,str>..."),
        pytest.param(Annotated[str, typer.Option(..., resolve_path=True)], "<str>"),
        pytest.param(Annotated[Any, typer.Option(..., resolve_path=True)], "<path>"),
        pytest.param(Annotated[Path, typer.Option(...)], "<path>"),
        pytest.param(Annotated[Path, typer.Option(..., dir_okay=False)], "<file>"),
        pytest.param(Annotated[Path, typer.Option(..., file_okay=False)], "<dir>"),
        pytest.param(Annotated[SomeEnum, typer.Option(...)], "<one|two|three>"),
        pytest.param(Annotated[SomeEnum, typer.Argument()], "<one|two|three>"),
        pytest.param(
            Annotated[SomeEnum, typer.Option(..., show_choices=False)], "<SomeEnum>"
        ),
        pytest.param(
            Annotated[list[SomeEnum], typer.Option(...)], "<list[one|two|three]>"
        ),
        pytest.param(
            Annotated[list[SomeEnum], typer.Option(..., show_choices=False)],
            "<list[SomeEnum]>",
        ),
        pytest.param(Annotated[Literal["x", "y"], typer.Option(...)], "<x|y>"),
        pytest.param(Annotated[typer.FileText, typer.Option(...)], "<FileText>"),
        pytest.param(Annotated[datetime, typer.Option(...)], "<datetime>"),
        pytest.param(
            Annotated[datetime, typer.Option(..., formats=["%Y-%m-%d", "%d/%m/%Y"])],
            "<%Y-%m-%d|%d/%m/%Y>",
        ),
    ],
)
def test_param_type_help_metavar(parameter: Any, expected_metavar: str) -> None:
    app = typer.Typer()

    @app.command()
    def with_default(value: parameter = "my_default"):
        pass  # pragma: no cover

    @app.command()
    def without_default(value: parameter):
        pass  # pragma: no cover

    result = runner.invoke(app, ["with-default", "--help"])
    assert result.exit_code == 0
    assert expected_metavar in result.output

    result = runner.invoke(app, ["without-default", "--help"])
    assert result.exit_code == 0
    assert expected_metavar in result.output


def test_metavar_preformatted_square_brackets() -> None:
    app = typer.Typer()

    @app.command()
    def main(value: Annotated[str, typer.Argument(metavar="[VALUE]")]):
        pass  # pragma: no cover

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "[VALUE]" in result.output
    assert "[[VALUE]]" not in result.output


def test_set_and_frozenset_options():
    app = typer.Typer()

    @app.command()
    def main(
        items: set[str] = set(),  # noqa: B006
        numbers: frozenset[int] = frozenset(),
        tags: set[str] | None = None,
    ):
        print(f"items={sorted(items)}:{type(items).__name__}")
        print(f"numbers={sorted(numbers)}:{type(numbers).__name__}")
        print(f"tags={sorted(tags) if tags is not None else None}")

    result = runner.invoke(app, [])
    assert result.exit_code == 0, result.output
    assert "items=[]:set" in result.output
    assert "numbers=[]:frozenset" in result.output
    assert "tags=None" in result.output

    result = runner.invoke(
        app,
        [
            "--items",
            "b",
            "--items",
            "a",
            "--items",
            "b",
            "--numbers",
            "2",
            "--numbers",
            "1",
            "--numbers",
            "2",
            "--tags",
            "x",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "items=['a', 'b']:set" in result.output
    assert "numbers=[1, 2]:frozenset" in result.output
    assert "tags=['x']" in result.output

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    assert "<set[str]>" in result.output
    assert "<frozenset[int]>" in result.output


def test_set_argument():
    app = typer.Typer()

    @app.command()
    def main(names: set[str]):
        print(sorted(names))

    result = runner.invoke(app, ["b", "a", "b"])
    assert result.exit_code == 0, result.output
    assert "['a', 'b']" in result.output

    result = runner.invoke(app, [])
    assert result.exit_code == 2, result.output
    assert "Missing argument 'names'" in result.output

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    assert "{names}..." in result.output
    assert "<set[str]>" in result.output


def test_set_of_enum_and_envvar():
    class Color(str, Enum):  # noqa: UP042
        red = "red"
        blue = "blue"

    app = typer.Typer()

    @app.command()
    def main(
        colors: Annotated[
            set[Color], typer.Option(case_sensitive=False, envvar="COLORS")
        ] = set(),  # noqa: B006
    ):
        print(sorted(color.value for color in colors))

    result = runner.invoke(app, ["--colors", "RED", "--colors", "Blue"])
    assert result.exit_code == 0, result.output
    assert "['blue', 'red']" in result.output

    result = runner.invoke(app, [], env={"COLORS": "red blue red"})
    assert result.exit_code == 0, result.output
    assert "['blue', 'red']" in result.output

    result = runner.invoke(app, ["--colors", "green"])
    assert result.exit_code == 2, result.output
    assert "'green' is not one of" in result.output

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    assert "<set[red|blue]>" in result.output


def test_set_default_shown_in_help():
    app = typer.Typer()

    @app.command()
    def main(
        items: set[str] = {"b", "a"},  # noqa: B006
        numbers: frozenset[int] = frozenset({2, 1}),
    ):
        print(sorted(items), sorted(numbers))

    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    assert "[default: a, b]" in result.output
    assert "[default: 1, 2]" in result.output

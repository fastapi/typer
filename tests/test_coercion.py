import os
from pathlib import Path

import pytest
import typer
from typer.core import _TyperParameter
from typer.testing import CliRunner

runner = CliRunner()


def test_coercion() -> None:
    app = typer.Typer()
    seen: dict[str, object] = {}

    @app.command()
    def main(items: list[int], active: bool = False, val=42):
        seen["items"] = items
        seen["active"] = active
        seen["val"] = val

    result = runner.invoke(app, ["1", "2", "--active", "--val", "7"])
    assert result.exit_code == 0, result.output
    assert seen == {"items": [1, 2], "active": True, "val": 7}


def test_coercion_invalid() -> None:
    app = typer.Typer()

    @app.command()
    def main(age: int):
        pass  # pragma: no cover

    result = runner.invoke(app, ["not-an-int"])
    assert "Input should be a valid integer" in result.stderr
    assert result.exit_code == 2


def test_coercion_path(tmp_path: Path) -> None:
    target = tmp_path / "config.txt"
    target.write_text("hello\n", encoding="utf-8")
    app = typer.Typer()
    seen: list[Path] = []

    @app.command()
    def main(config: Path = typer.Option(..., exists=True)):
        seen.append(config)

    result = runner.invoke(app, ["--config", str(target)])
    assert result.exit_code == 0
    assert seen == [target]


def test_coercion_path_dash(tmp_path: Path) -> None:
    """Ensure that allow_dash=True is honored with a Path annotation."""
    existing = tmp_path / "config.txt"
    existing.write_text("hello\n", encoding="utf-8")
    app = typer.Typer()
    seen: list[Path] = []

    @app.command()
    def main(config: Path = typer.Argument(..., allow_dash=True, exists=True)):
        seen.append(config)

    # regression test, cf. #2020
    result = runner.invoke(app, ["-"])
    assert result.exit_code == 0, result.output
    assert seen == [Path("-")]

    # ensure an existing file still passes
    result = runner.invoke(app, [str(existing)])
    assert result.exit_code == 0, result.output
    assert seen == [Path("-"), existing]

    # ensure a missing file still errors
    result = runner.invoke(app, [str(tmp_path / "missing.txt")])
    assert result.exit_code == 2


def test_coercion_tuple_files(tmp_path: Path) -> None:
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("first-content\n", encoding="utf-8")
    second.write_text("second-content\n", encoding="utf-8")
    app = typer.Typer()
    seen: list[str] = []

    @app.command()
    def main(files: tuple[typer.FileText, typer.FileText]):
        seen.append(files[0].read())
        seen.append(files[1].read())

    result = runner.invoke(app, [str(first), str(second)])
    assert result.exit_code == 0, result.output
    assert seen == ["first-content\n", "second-content\n"]


def test_coercion_tuple_file_modes(tmp_path: Path) -> None:
    """Ensure that each file gets the correct mode (edge case for bwd-compat)"""
    read_file = tmp_path / "read.txt"
    write_file = tmp_path / "write.bin"
    read_file.write_text("hello\n", encoding="utf-8")
    app = typer.Typer()
    seen: dict[str, object] = {}

    @app.command()
    def main(files: tuple[typer.FileText, typer.FileBinaryWrite]):
        seen["text"] = files[0].read()
        files[1].write(b"world")
        files[1].close()

    result = runner.invoke(app, [str(read_file), str(write_file)])
    assert result.exit_code == 0, result.output
    assert seen["text"] == "hello\n"
    assert write_file.read_bytes() == b"world"


def test_coercion_tuple_file_and_int(tmp_path: Path) -> None:
    """Ensure that each tuple element is parsed correctly (edge case for bwd-compat)"""
    from pydantic import PositiveInt

    some_file = tmp_path / "f.txt"
    some_file.write_text("content\n", encoding="utf-8")
    app = typer.Typer()
    seen: dict[str, object] = {}

    @app.command()
    def main(files: tuple[PositiveInt, typer.FileText]):
        seen["count"] = files[0]
        seen["text"] = files[1].read()

    result = runner.invoke(app, ["42", str(some_file)])
    assert result.exit_code == 0, result.output
    assert seen["count"] == 42
    assert seen["text"] == "content\n"

    result = runner.invoke(app, ["0", str(some_file)])
    assert result.exit_code == 2
    assert "Input should be greater than 0" in result.output


def test_list_rejects_none() -> None:
    app = typer.Typer()

    @app.command()
    def main(items: list[int] = typer.Option([1, None])):
        pass  # pragma: no cover

    result = runner.invoke(app)
    assert "Invalid value for '--items'" in result.stderr
    assert "Input should be a valid integer" in result.stderr
    assert result.exit_code == 2


def test_tuple_rejects_none() -> None:
    app = typer.Typer()

    @app.command()
    def main(pair: tuple[int, str] = (1, None)):
        pass  # pragma: no cover

    help_result = runner.invoke(app, ["--help"])
    assert help_result.exit_code == 0
    assert "[default: 1, None]" in help_result.output

    result = runner.invoke(app)
    assert "Invalid value for '--pair'" in result.stderr
    assert "None is not a valid string" in result.stderr
    assert result.exit_code == 2


def test_passthrough_runtime_param_default() -> None:
    class Widget:
        def __init__(self, value: int) -> None:
            self.value = value

    app = typer.Typer()
    seen: dict[str, Widget] = {}

    @app.command()
    def main(val=Widget(42)):
        seen["val"] = val

    param = next(p for p in typer.main.get_command(app).params if p.name == "val")
    assert isinstance(param, _TyperParameter)
    assert param.get_runtime_param() is not None
    assert param.get_runtime_param().annotation is Widget

    result = runner.invoke(app)
    assert result.exit_code == 0
    assert isinstance(seen["val"], Widget)
    assert seen["val"].value == 42

    result = runner.invoke(app, ["--val", "666"])
    assert result.exit_code == 2
    # This doesn't work because there's no parser
    assert "is not a valid Widget" in result.output


def test_widget_parsed_from_cli_with_parser() -> None:
    class Widget:
        def __init__(self, value: int) -> None:
            self.value = value

    def parse_widget(value: str) -> Widget:
        return Widget(int(value))

    app = typer.Typer()
    seen: dict[str, Widget] = {}

    @app.command()
    def main(val: Widget = typer.Option("42", parser=parse_widget)):
        seen["val"] = val

    param = next(p for p in typer.main.get_command(app).params if p.name == "val")
    assert isinstance(param, _TyperParameter)
    assert param.get_runtime_param() is not None
    assert param.get_runtime_param().annotation is Widget

    result = runner.invoke(app)
    assert result.exit_code == 0
    assert isinstance(seen["val"], Widget)
    assert seen["val"].value == 42

    result = runner.invoke(app, ["--val", "666"])
    assert result.exit_code == 0
    assert isinstance(seen["val"], Widget)
    assert seen["val"].value == 666


def test_plugin_when_previously_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typer._adapters import disabled_pydantic_plugins

    monkeypatch.delenv("PYDANTIC_DISABLE_PLUGINS", raising=False)
    with disabled_pydantic_plugins():
        assert os.environ["PYDANTIC_DISABLE_PLUGINS"] == "1"
    assert "PYDANTIC_DISABLE_PLUGINS" not in os.environ


def test_plugin_when_previously_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typer._adapters import disabled_pydantic_plugins

    monkeypatch.setenv("PYDANTIC_DISABLE_PLUGINS", "0")
    with disabled_pydantic_plugins():
        assert os.environ["PYDANTIC_DISABLE_PLUGINS"] == "1"
    assert os.environ["PYDANTIC_DISABLE_PLUGINS"] == "0"

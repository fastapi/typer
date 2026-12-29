import os
import sys
from io import StringIO
from pathlib import Path
from typing import Annotated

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


def test_file_parser() -> None:
    app = typer.Typer()

    @app.command()
    def main(source: Annotated[typer.FileText, typer.Option(parser=StringIO)]):
        print(source.read())

    result = runner.invoke(app, ["--source", "hello"])
    assert result.exit_code == 0
    assert result.stdout == "hello\n"


def test_file_parser_open(tmp_path: Path) -> None:
    app = typer.Typer()
    stream = StringIO("default")
    opened = []

    @app.command()
    def main(source: Annotated[typer.FileText, typer.Option(parser=open)] = stream):
        opened.append(source)
        print(source.read())

    result = runner.invoke(app)
    assert result.exit_code == 0
    assert result.stdout == "default\n"
    assert not stream.closed

    path = tmp_path / "source.txt"
    path.write_text("hello", encoding="utf-8")
    result = runner.invoke(app, ["--source", str(path)])
    assert result.exit_code == 0
    assert result.stdout == "hello\n"
    assert opened[-1].closed

    result = runner.invoke(app, ["--source", str(tmp_path / "missing.txt")])
    assert result.exit_code == 2
    assert "missing.txt" in result.output


def test_file_parser_stdout() -> None:
    app = typer.Typer()

    @app.command()
    def main(
        output: Annotated[
            typer.FileTextWrite, typer.Option(parser=lambda _: sys.stdout)
        ],
    ):
        output.write("hello")

    result = runner.invoke(app, ["--output", "-"])
    assert result.exit_code == 0
    assert result.stdout == "hello"


def test_file_list_validator(tmp_path: Path) -> None:
    from pydantic import AfterValidator

    app = typer.Typer()
    first = tmp_path / "first.txt"
    first.write_text("hello", encoding="utf-8")
    empty = tmp_path / "empty.txt"
    empty.touch()
    opened = []

    def reject_empty(file):
        opened.append(file)
        if not file.read():
            raise ValueError("Empty file")
        return file

    @app.command()
    def main(files: list[Annotated[typer.FileText, AfterValidator(reject_empty)]]):
        pass  # pragma: no cover

    result = runner.invoke(app, [str(first), str(empty)])
    assert result.exit_code == 2
    assert "Empty file" in result.output
    assert len(opened) == 2
    assert all(file.closed for file in opened)


@pytest.mark.parametrize("lazy", [False, True])
@pytest.mark.parametrize("reject", ["validator", "callback", "confirmation"])
def test_file_validator_atomic_prompt(tmp_path: Path, lazy: bool, reject: str) -> None:
    from pydantic import AfterValidator

    app = typer.Typer()
    original = tmp_path / "existing.txt"
    original.write_text("original", encoding="utf-8")
    target = tmp_path / "new.txt"

    def check_output(file):
        assert file.writable()  # Open the stream even when the file is lazy.
        if reject == "validator" and Path(file.name).exists():
            raise ValueError("File already exists")
        return file

    def prevent_overwrite(file):
        if Path(file.name).exists():
            raise typer.BadParameter("File already exists")
        return file

    @app.command()
    def main(
        output: Annotated[
            typer.FileTextWrite,
            typer.Option(
                prompt=True,
                atomic=True,
                lazy=lazy,
                confirmation_prompt=reject == "confirmation",
                callback=prevent_overwrite if reject == "callback" else None,
            ),
            AfterValidator(check_output),
        ],
    ):
        output.write("new")
        raise typer.Exit()

    if reject == "confirmation":
        answers = f"{original}\n{target}\n{target}\n{target}\n"
        error = "The two entered values do not match."
    else:
        answers = f"{original}\n{target}\n"
        error = "File already exists"
    result = runner.invoke(app, input=answers)
    assert result.exit_code == 0
    assert error in result.output
    assert original.read_text() == "original"
    assert target.read_text() == "new"
    assert set(tmp_path.iterdir()) == {original, target}


def _output_app(*, atomic: bool, lazy: bool | None = None) -> typer.Typer:
    from pydantic import AfterValidator

    app = typer.Typer()

    def check_output(file):
        assert file.writable()
        return file

    def complete_name(ctx: typer.Context):
        return [Path(ctx.params["output"].name).stem]

    @app.command()
    def main(
        output: Annotated[
            typer.FileTextWrite,
            typer.Option(atomic=atomic, lazy=lazy),
            AfterValidator(check_output),
        ],
        count: int = 1,
        name: Annotated[str, typer.Option(autocompletion=complete_name)] = "",
    ):
        pass  # pragma: no cover

    return app


@pytest.mark.parametrize("lazy", [False, True])
def test_atomic_file_invalid_option(tmp_path: Path, lazy: bool) -> None:
    app = _output_app(atomic=True, lazy=lazy)
    target = tmp_path / "output.txt"
    target.write_text("original", encoding="utf-8")

    result = runner.invoke(app, ["--output", str(target), "--count", "invalid"])
    assert result.exit_code == 2
    assert "--count" in result.output
    assert target.read_text() == "original"
    assert list(tmp_path.iterdir()) == [target]


def _check_file_completion(app: typer.Typer, tmp_path: Path) -> None:
    target = tmp_path / "output.txt"
    target.write_text("original", encoding="utf-8")

    result = runner.invoke(
        app,
        prog_name="app",
        env={
            "_APP_COMPLETE": "complete_bash",
            "COMP_WORDS": f'app --output "{target.as_posix()}" --name out',
            "COMP_CWORD": "4",
        },
    )
    assert result.exit_code == 0
    assert result.stdout == "output\n"
    assert target.read_text() == "original"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize("atomic", [False, True])
def test_file_validator_completion(tmp_path: Path, atomic: bool) -> None:
    _check_file_completion(_output_app(atomic=atomic), tmp_path)


@pytest.mark.parametrize("file_type", [typer.FileTextWrite, typer.FileBinaryWrite])
def test_output_file_callback_completion(tmp_path: Path, file_type: type) -> None:
    app = typer.Typer()

    def remember_name(ctx: typer.Context, file):
        assert file.writable()
        ctx.meta["name"] = Path(file.name).stem
        return file

    def complete_name(ctx: typer.Context):
        assert ctx.params["output"].writable()
        return [ctx.meta["name"]]

    @app.command()
    def main(
        output: Annotated[file_type, typer.Option(callback=remember_name)],
        name: Annotated[str, typer.Option(autocompletion=complete_name)],
    ):
        pass  # pragma: no cover

    _check_file_completion(app, tmp_path)


def test_file_parser_completion(tmp_path: Path) -> None:
    app = typer.Typer()

    def complete_name(ctx: typer.Context):
        return [ctx.params["output"]]

    @app.command()
    def main(
        output: Annotated[
            typer.FileText,
            typer.Option(
                parser=lambda path: open(path, "w"),
                callback=lambda file: Path(file.name).stem,
            ),
        ],
        name: Annotated[str, typer.Option(autocompletion=complete_name)],
    ):
        pass  # pragma: no cover

    _check_file_completion(app, tmp_path)


@pytest.mark.parametrize("lazy", [False, True])
def test_atomic_file_exit(tmp_path: Path, lazy: bool) -> None:
    app = typer.Typer()
    target = tmp_path / "output.txt"

    @app.command()
    def main(
        output: Annotated[typer.FileTextWrite, typer.Option(atomic=True, lazy=lazy)],
    ):
        with output:
            output.write("saved")
            raise typer.Exit()

    result = runner.invoke(app, ["--output", str(target)])
    assert result.exit_code == 0
    assert target.read_text() == "saved"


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
    def main(files: tuple[typer.FileText, PositiveInt]):
        seen["text"] = files[0].read()
        seen["count"] = files[1]

    result = runner.invoke(app, [str(some_file), "42"])
    assert result.exit_code == 0, result.output
    assert seen["count"] == 42
    assert seen["text"] == "content\n"

    result = runner.invoke(app, [str(tmp_path / "missing.txt"), "0"])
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

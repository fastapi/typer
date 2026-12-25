from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial009 import app

runner = CliRunner()


def test_bytes():
    result = runner.invoke(app, ["hello", "aGVsbG8="])
    assert result.exit_code == 0
    assert result.stdout == "b'hello'\nb'hello'\n"


def test_invalid_base64():
    result = runner.invoke(app, ["hello", "a"])
    assert result.exit_code == 2
    assert "Invalid value for 'encoded'" in result.output

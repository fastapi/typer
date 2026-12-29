from typer.testing import CliRunner

from docs_src.multiple_values.arguments_with_multiple_values.tutorial003 import app

runner = CliRunner()


def test_numbers():
    result = runner.invoke(app, ["2", "1", "2"])
    assert result.exit_code == 0
    assert result.stdout == "(2, 1, 2)\n"


def test_invalid_number():
    result = runner.invoke(app, ["2", "hello"])
    assert result.exit_code == 2
    assert "Invalid value for 'numbers'" in result.output

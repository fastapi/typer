from typer.testing import CliRunner

from docs_src.parameter_types.number.tutorial004 import app

runner = CliRunner()


def test_total():
    result = runner.invoke(app, ["0.10", "--quantity", "3"])
    assert result.exit_code == 0
    assert result.stdout == "Total: 0.30\n"


def test_invalid_price():
    result = runner.invoke(app, ["free"])
    assert result.exit_code == 2
    assert "Invalid value for 'price'" in result.output


def test_negative_quantity():
    result = runner.invoke(app, ["0.10", "--quantity", "-1"])
    assert result.exit_code == 2
    assert "Invalid value for '--quantity'" in result.output

from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial002 import app

runner = CliRunner()


def test_seat():
    result = runner.invoke(app, ["2", "--row", "b"])
    assert result.exit_code == 0
    assert result.stdout == "Row B, seat 2\n"


def test_invalid_seat():
    result = runner.invoke(app, ["0"])
    assert result.exit_code == 2
    assert "Invalid value for 'seat'" in result.output
    assert "Input should be greater than 0" in result.output

import pytest
from typer.testing import CliRunner

from docs_src.parameter_types.number.tutorial006 import app

runner = CliRunner()


def test_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "0<x<1" in result.output


def test_probability():
    result = runner.invoke(app, ["0.5"])
    assert result.exit_code == 0
    assert result.stdout == "Probability: 0.5\n"


@pytest.mark.parametrize(
    ("value", "error"), [("0", "greater than 0"), ("1", "less than 1")]
)
def test_invalid_probability(value, error):
    result = runner.invoke(app, [value])
    assert result.exit_code == 2
    assert error in result.output

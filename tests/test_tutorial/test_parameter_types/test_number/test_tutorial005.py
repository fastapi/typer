import pytest
from typer.testing import CliRunner

from docs_src.parameter_types.number.tutorial005 import app

runner = CliRunner()


def test_temperature():
    result = runner.invoke(app, ["20"])
    assert result.exit_code == 0
    assert result.stdout == "68.0 F\n"


@pytest.mark.parametrize("value", ["inf", "NaN"])
def test_non_finite_float(value):
    result = runner.invoke(app, [value])
    assert result.exit_code == 2
    assert "Invalid value for 'celsius'" in result.output

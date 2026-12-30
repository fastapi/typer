import pytest
from typer.testing import CliRunner

from docs_src.parameter_types.string.tutorial001 import app

runner = CliRunner()


def test_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "3<=len(x)<=12" in result.output
    assert "^[A-Z]{2}$" in result.output


def test_username_and_country():
    result = runner.invoke(app, ["Rick", "--country", "US"])
    assert result.exit_code == 0
    assert result.stdout == "Rick from US\n"


@pytest.mark.parametrize(
    ("username", "country", "error"),
    [
        ("Al", "US", "at least 3 characters"),
        ("RickAndMorty1", "US", "at most 12 characters"),
        ("Rick", "us", "should match pattern"),
    ],
)
def test_invalid_value(username, country, error):
    result = runner.invoke(app, [username, "--country", country])
    assert result.exit_code == 2
    assert error in result.output

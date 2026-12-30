from typer.testing import CliRunner

from docs_src.multiple_values.options_with_multiple_values.tutorial002 import app

runner = CliRunner()


def test_users():
    result = runner.invoke(app, ["--user", "Rick", "50", "--user", "Morty", "3"])
    assert result.exit_code == 0
    assert result.stdout == "[('Rick', 50), ('Morty', 3)]\n"


def test_incomplete_user():
    result = runner.invoke(app, ["--user", "Rick", "50", "--user", "Morty"])
    assert result.exit_code == 2
    assert "Option '--user' requires 2 arguments" in result.output

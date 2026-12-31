from typer.testing import CliRunner

from docs_src.multiple_values.multiple_options.tutorial004 import app

runner = CliRunner()


def test_users():
    result = runner.invoke(app, ["--user", "Rick", "--user", "Morty"])
    assert result.exit_code == 0
    assert result.stdout == "Hello Rick\nHello Morty\n"


def test_too_few_users():
    result = runner.invoke(app, ["--user", "Rick"])
    assert result.exit_code == 2
    assert "at least 2 items" in result.output


def test_short_username():
    result = runner.invoke(app, ["--user", "Rick", "--user", "Al"])
    assert result.exit_code == 2
    assert "at least 3 characters" in result.output

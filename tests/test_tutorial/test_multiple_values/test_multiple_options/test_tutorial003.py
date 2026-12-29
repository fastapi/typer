from typer.testing import CliRunner

from docs_src.multiple_values.multiple_options.tutorial003 import app

runner = CliRunner()


def test_unique_users():
    result = runner.invoke(app, ["--user", "Rick", "--user", "Morty", "--user", "Rick"])
    assert result.exit_code == 0
    assert result.stdout == "Hello Morty\nHello Rick\n"


def test_exclude():
    result = runner.invoke(
        app, ["--user", "Rick", "--user", "Morty", "--exclude", "Rick"]
    )
    assert result.exit_code == 0
    assert result.stdout == "Hello Morty\n"

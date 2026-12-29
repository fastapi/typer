from typer.testing import CliRunner

from docs_src.multiple_values.multiple_options.tutorial003 import app

runner = CliRunner()


def test_unique_users():
    result = runner.invoke(
        app, ["--user", "Rick", "--user", "Camila", "--user", "Rick"]
    )
    assert result.exit_code == 0
    assert result.stdout == "Hello Camila\nHello Rick\n"


def test_exclude():
    result = runner.invoke(
        app, ["--user", "Rick", "--user", "Camila", "--exclude", "Rick"]
    )
    assert result.exit_code == 0
    assert result.stdout == "Hello Camila\n"

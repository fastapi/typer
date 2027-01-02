from typer.testing import CliRunner

from .main import app

runner = CliRunner()


def test_app():
    result = runner.invoke(app, ["Camila", "--city", "Berlin"])
    assert result.exit_code == 0
    assert "Hello Camila" in result.output
    assert "Let's have a coffee in Berlin" in result.output


def test_missing_name():
    result = runner.invoke(app, [])
    assert result.exit_code == 2
    assert "Missing argument 'name'" in result.stderr

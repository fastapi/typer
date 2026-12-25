from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial004 import app

runner = CliRunner()


def test_import():
    result = runner.invoke(
        app, ["ftp://example.com/file", "postgresql://user@localhost/db"]
    )
    assert result.exit_code == 0
    assert result.stdout == "Reading from example.com\nWriting to localhost\n"


def test_invalid_url():
    result = runner.invoke(app, ["example.com", "postgresql://user@localhost/db"])
    assert result.exit_code == 2
    assert "Invalid value for 'source'" in result.output


def test_invalid_database():
    result = runner.invoke(app, ["ftp://example.com/file", "https://example.com"])
    assert result.exit_code == 2
    assert "Invalid value for 'database'" in result.output

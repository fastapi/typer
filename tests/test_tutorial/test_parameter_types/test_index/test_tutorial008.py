from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial008 import app

runner = CliRunner()


def test_email_and_password():
    result = runner.invoke(app, ["camila@EXAMPLE.COM"], input="typerrocks\n")
    assert result.exit_code == 0
    assert "Email: camila@example.com" in result.output
    assert "Password: **********" in result.output
    assert "typerrocks" not in result.output


def test_invalid_email():
    result = runner.invoke(app, ["camila"], input="typerrocks\n")
    assert result.exit_code == 2
    assert "Invalid value for 'email'" in result.output

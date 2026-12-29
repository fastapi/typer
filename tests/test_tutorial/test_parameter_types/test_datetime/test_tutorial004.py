from typer.testing import CliRunner

from docs_src.parameter_types.datetime.tutorial004 import app

runner = CliRunner()


def test_validity():
    result = runner.invoke(app, ["2000-01-01", "2100-01-01"])
    assert result.exit_code == 0
    assert result.stdout == "Valid for 36525 days\n"


def test_future_issue_date():
    result = runner.invoke(app, ["2100-01-01", "2100-01-02"])
    assert result.exit_code == 2
    assert "Invalid value for 'issued'" in result.output


def test_past_expiration_date():
    result = runner.invoke(app, ["2000-01-01", "2000-01-02"])
    assert result.exit_code == 2
    assert "Invalid value for 'expires'" in result.output

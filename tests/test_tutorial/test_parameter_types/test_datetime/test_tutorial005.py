from typer.testing import CliRunner

from docs_src.parameter_types.datetime.tutorial005 import app

runner = CliRunner()


def test_aware_datetime():
    result = runner.invoke(app, ["2026-03-14T12:00:00+02:00"])
    assert result.exit_code == 0
    assert result.stdout == "Meeting starts at 2026-03-14 10:00:00+00:00\n"


def test_missing_time_zone():
    result = runner.invoke(app, ["2026-03-14T12:00:00"])
    assert result.exit_code == 2
    assert "Invalid value for 'start'" in result.output

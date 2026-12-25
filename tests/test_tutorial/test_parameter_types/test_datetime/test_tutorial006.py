from typer.testing import CliRunner

from docs_src.parameter_types.datetime.tutorial006 import app

runner = CliRunner()


def test_naive_datetime():
    result = runner.invoke(app, ["2026-03-14T12:00:00"])
    assert result.exit_code == 0
    assert result.stdout == "Meeting starts at 12:00:00 local time\n"


def test_unexpected_time_zone():
    result = runner.invoke(app, ["2026-03-14T12:00:00+02:00"])
    assert result.exit_code == 2
    assert "Invalid value for 'start'" in result.output

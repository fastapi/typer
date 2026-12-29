import pytest
from typer.testing import CliRunner

from docs_src.parameter_types.datetime.tutorial003 import app

runner = CliRunner()


def test_meeting():
    result = runner.invoke(app, ["2026-03-14", "09:00", "--duration", "01:30:00"])
    assert result.exit_code == 0
    assert result.stdout == "Ends at 2026-03-14 10:30:00\n"


@pytest.mark.parametrize(
    ("args", "param"),
    [
        (["2026-02-30", "09:00"], "day"),
        (["2026-03-14", "25:00"], "start"),
        (["2026-03-14", "09:00", "--duration", "soon"], "--duration"),
    ],
)
def test_invalid(args, param):
    result = runner.invoke(app, args)
    assert result.exit_code == 2
    assert f"Invalid value for '{param}'" in result.output

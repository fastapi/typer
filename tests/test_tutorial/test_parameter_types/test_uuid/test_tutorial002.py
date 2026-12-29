from typer.testing import CliRunner

from docs_src.parameter_types.uuid.tutorial002 import app

runner = CliRunner()


def test_uuid4():
    result = runner.invoke(app, ["d48edaa6-871a-4082-a196-4daab372d4a1"])
    assert result.exit_code == 0
    assert result.stdout == "User ID is d48edaa6871a4082a1964daab372d4a1\n"


def test_uuid1():
    result = runner.invoke(app, ["f47ac10b-58cc-11cf-a447-001122334455"])
    assert result.exit_code == 2
    assert "Invalid value for 'user_id'" in result.output

from typer.testing import CliRunner

from docs_src.parameter_types.enum.tutorial005 import app

runner = CliRunner()


def test_order():
    result = runner.invoke(
        app, ["2", "chocolate", "--topping", "nuts", "--topping", "fudge"]
    )
    assert result.exit_code == 0
    assert result.stdout == "2 scoops of chocolate with nuts and fudge\n"


def test_invalid_flavor():
    result = runner.invoke(app, ["2", "mint", "--topping", "nuts"])
    assert result.exit_code == 2
    assert "Invalid value for 'scoops'" in result.output
    assert "'mint' is not one of" in result.output


def test_invalid_topping():
    result = runner.invoke(
        app, ["2", "vanilla", "--topping", "nuts", "--topping", "caramel"]
    )
    assert result.exit_code == 2
    assert "Invalid value for '--topping'" in result.output
    assert "'caramel' is not one of" in result.output


def test_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "<int,vanilla|chocolate>" in result.output
    assert "<list[nuts|fudge]>" in result.output

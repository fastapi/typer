from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial006 import app

runner = CliRunner()


def test_address_in_network():
    result = runner.invoke(app, ["2001:db8::1", "2001:db8::/32"])
    assert result.exit_code == 0
    assert result.stdout == "True\n"


def test_ipv4_address():
    result = runner.invoke(app, ["192.0.2.1", "2001:db8::/32"])
    assert result.exit_code == 2
    assert "Invalid value for 'address'" in result.output


def test_ipv4_network():
    result = runner.invoke(app, ["2001:db8::1", "192.0.2.0/24"])
    assert result.exit_code == 2
    assert "Invalid value for 'network'" in result.output

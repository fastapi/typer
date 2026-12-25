import pytest
from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial007 import app

runner = CliRunner()


@pytest.mark.parametrize(
    ("address", "network"),
    [("192.0.2.1", "192.0.2.0/24"), ("2001:db8::1", "2001:db8::/32")],
)
def test_address_in_network(address, network):
    result = runner.invoke(app, [address, network])
    assert result.exit_code == 0
    assert result.stdout == "True\n"


def test_invalid_address():
    result = runner.invoke(app, ["192.0.2.256", "192.0.2.0/24"])
    assert result.exit_code == 2
    assert "Invalid value for 'address'" in result.output


def test_invalid_network():
    result = runner.invoke(app, ["192.0.2.1", "192.0.2.0/33"])
    assert result.exit_code == 2
    assert "Invalid value for 'network'" in result.output

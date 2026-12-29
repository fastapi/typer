from typer.testing import CliRunner

from docs_src.parameter_types.index.tutorial003 import app

runner = CliRunner()


def test_download():
    result = runner.invoke(app, ["https://example.com/archive.zip", "5MiB"])
    assert result.exit_code == 0
    assert result.stdout == "Download up to 5242880 bytes from example.com\n"


def test_invalid_url():
    result = runner.invoke(app, ["ftp://example.com", "5MiB"])
    assert result.exit_code == 2
    assert "Invalid value for 'url'" in result.output


def test_invalid_size():
    result = runner.invoke(app, ["https://example.com", "5meters"])
    assert result.exit_code == 2
    assert "Invalid value for 'max_size'" in result.output

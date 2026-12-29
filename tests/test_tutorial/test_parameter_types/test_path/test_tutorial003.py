from pathlib import Path

from typer.testing import CliRunner

from docs_src.parameter_types.path.tutorial003 import app

runner = CliRunner()


def test_paths(tmp_path: Path):
    config = tmp_path / "config.txt"
    config.touch()
    source = tmp_path / "photos"
    source.mkdir()
    backup = tmp_path / "photos.zip"

    result = runner.invoke(app, [str(config), str(source), str(backup)])
    assert result.exit_code == 0
    assert result.stdout == "Backing up photos to photos.zip using config.txt\n"

    for paths, param in [
        ((source, source, backup), "config"),
        ((config, config, backup), "source"),
        ((config, source, config), "backup"),
        ((config, source, tmp_path / "missing" / "photos.zip"), "backup"),
    ]:
        result = runner.invoke(app, [str(path) for path in paths])
        assert result.exit_code == 2
        assert f"Invalid value for '{param}'" in result.output

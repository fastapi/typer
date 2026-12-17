import subprocess
import sys
from pathlib import Path

import pytest

ACCEPTED_MODULES = {"rich._extension", "rich"}


def test_rich_not_imported_unnecessary():
    file_path = Path(__file__).parent / "assets/print_modules.py"
    result = subprocess.run(
        [sys.executable, "-m", "coverage", "run", str(file_path)],
        capture_output=True,
        encoding="utf-8",
    )
    modules = result.stdout.splitlines()
    modules = [
        module
        for module in modules
        if module not in ACCEPTED_MODULES and module.startswith("rich")
    ]
    assert not modules


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="help"),
        pytest.param(["users", "create"], id="error"),
    ],
)
def test_rich_markdown_and_traceback_not_imported_for_help_and_errors(
    args: list[str],
):
    file_path = Path(__file__).parent / "assets/print_modules_at_exit.py"
    result = subprocess.run(
        [sys.executable, "-m", "coverage", "run", str(file_path), *args],
        capture_output=True,
        encoding="utf-8",
    )
    modules = result.stdout.splitlines()
    assert "rich" in modules
    assert "rich.markdown" not in modules
    assert "rich.traceback" not in modules

import subprocess
import sys
from pathlib import Path

import pytest


def get_imported_modules(*args: str) -> list[str]:
    file_path = Path(__file__).parent / "assets/print_modules_at_exit.py"
    result = subprocess.run(
        [sys.executable, "-m", "coverage", "run", str(file_path), *args],
        capture_output=True,
        encoding="utf-8",
    )
    return result.stdout.splitlines()


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["hello"], id="no-parameters"),
        pytest.param(["flag", "--force"], id="flag"),
        pytest.param(["users", "create", "--help"], id="subcommand-help"),
        pytest.param(["users", "create"], id="missing-argument"),
    ],
)
def test_pydantic_not_imported_without_values_to_validate(args: list[str]):
    modules = get_imported_modules(*args)
    assert "typer" in modules
    assert "pydantic" not in modules


def test_pydantic_imported_to_validate_values():
    modules = get_imported_modules("users", "create", "Camila")
    assert "pydantic" in modules

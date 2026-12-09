import subprocess
import sys
import textwrap

import pytest
import typer
from typer.main import get_command


def test_invalid_group_class_raises_type_error():
    class InvalidGroup:
        def __init__(self, **kwargs):
            pytest.fail("the invalid class was instantiated")

    app = typer.Typer(cls=InvalidGroup, add_completion=False)

    @app.callback()
    def callback():
        pass

    with pytest.raises(TypeError, match="should be a subclass of"):
        get_command(app)


def test_invalid_group_class_under_optimized_python():
    script = textwrap.dedent(
        """
        import typer
        from typer.core import TyperGroup
        from typer.main import get_command

        class InvalidGroup:
            def __init__(self, **kwargs):
                raise RuntimeError("the invalid class was instantiated")

        class CustomGroup(TyperGroup):
            pass

        def build(cls):
            app = typer.Typer(cls=cls, add_completion=False)

            @app.callback()
            def callback():
                pass

            return get_command(app)

        try:
            build(InvalidGroup)
        except TypeError as exc:
            print(exc)
        else:
            raise RuntimeError("the invalid group class was accepted")
        if not isinstance(build(CustomGroup), CustomGroup):
            raise RuntimeError("the valid group class was ignored")
        """
    )
    result = subprocess.run(
        [sys.executable, "-O", "-c", script], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert "should be a subclass of" in result.stdout

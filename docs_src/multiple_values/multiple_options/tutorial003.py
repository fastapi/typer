from typing import Annotated

import typer

app = typer.Typer()


@app.command()
def main(
    user: Annotated[set[str], typer.Option()],
    exclude: frozenset[str] = frozenset(),
):
    for name in sorted(user - exclude):
        print(f"Hello {name}")


if __name__ == "__main__":
    app()

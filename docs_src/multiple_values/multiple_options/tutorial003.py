from typing import Annotated

import typer

app = typer.Typer()


@app.command()
def main(
    users: Annotated[set[str], typer.Option("--user")],
    exclude: frozenset[str] = frozenset(),
):
    for user in sorted(users - exclude):
        print(f"Hello {user}")


if __name__ == "__main__":
    app()

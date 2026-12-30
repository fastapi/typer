from typing import Annotated

import typer

app = typer.Typer()


@app.command()
def main(user: Annotated[list[tuple[str, int]], typer.Option()]):
    print(user)


if __name__ == "__main__":
    app()

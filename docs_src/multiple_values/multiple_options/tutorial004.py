from typing import Annotated

import typer
from pydantic import Field

app = typer.Typer()

Username = Annotated[str, Field(min_length=3)]


@app.command()
def main(user: Annotated[list[Username], typer.Option(min_length=2)]):
    for name in user:
        print(f"Hello {name}")


if __name__ == "__main__":
    app()

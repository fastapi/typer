from typing import Annotated

import typer
from pydantic import AfterValidator, PositiveInt

app = typer.Typer()


@app.command()
def main(
    seat: PositiveInt,
    row: Annotated[str, typer.Option(), AfterValidator(str.upper)] = "A",
):
    print(f"Row {row}, seat {seat}")


if __name__ == "__main__":
    app()

from typing import Annotated

import typer

app = typer.Typer()


@app.command()
def main(probability: Annotated[float, typer.Argument(gt=0, lt=1)]):
    print(f"Probability: {probability}")


if __name__ == "__main__":
    app()

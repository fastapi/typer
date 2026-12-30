from typing import Annotated

import typer

app = typer.Typer()


@app.command()
def main(
    ID: Annotated[int, typer.Argument(ge=0, le=1000)],
    rank: Annotated[int, typer.Option(le=10, clamp=True)] = 0,
    score: Annotated[float, typer.Option(ge=0, le=100, clamp=True)] = 0,
):
    print(f"ID is {ID}")
    print(f"--rank is {rank}")
    print(f"--score is {score}")


if __name__ == "__main__":
    app()

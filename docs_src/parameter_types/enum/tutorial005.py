from typing import Annotated, Literal

import typer

app = typer.Typer()


@app.command()
def main(
    scoops: tuple[int, Literal["vanilla", "chocolate"]],
    toppings: Annotated[list[Literal["nuts", "fudge"]], typer.Option("--topping")],
):
    count, flavor = scoops
    print(f"{count} scoops of {flavor} with {' and '.join(toppings)}")


if __name__ == "__main__":
    app()

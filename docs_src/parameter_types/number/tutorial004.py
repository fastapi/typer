from decimal import Decimal

import typer
from pydantic import NonNegativeInt

app = typer.Typer()


@app.command()
def main(price: Decimal, quantity: NonNegativeInt = 1):
    print(f"Total: {price * quantity}")


if __name__ == "__main__":
    app()

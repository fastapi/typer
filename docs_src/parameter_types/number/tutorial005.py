import typer
from pydantic import FiniteFloat

app = typer.Typer()


@app.command()
def main(celsius: FiniteFloat):
    print(f"{celsius * 1.8 + 32} F")


if __name__ == "__main__":
    app()

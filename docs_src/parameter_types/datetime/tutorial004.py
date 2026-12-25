import typer
from pydantic import FutureDate, PastDate

app = typer.Typer()


@app.command()
def main(issued: PastDate, expires: FutureDate):
    print(f"Valid for {(expires - issued).days} days")


if __name__ == "__main__":
    app()

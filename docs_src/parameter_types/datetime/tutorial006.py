import typer
from pydantic import NaiveDatetime

app = typer.Typer()


@app.command()
def main(start: NaiveDatetime):
    print(f"Meeting starts at {start.time()} local time")


if __name__ == "__main__":
    app()

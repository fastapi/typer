from datetime import UTC

import typer
from pydantic import AwareDatetime

app = typer.Typer()


@app.command()
def main(start: AwareDatetime):
    print(f"Meeting starts at {start.astimezone(UTC)}")


if __name__ == "__main__":
    app()

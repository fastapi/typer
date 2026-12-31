from typing import Annotated

import typer

app = typer.Typer()


@app.command()
def main(
    username: Annotated[str, typer.Argument(min_length=3, max_length=12)],
    country: Annotated[str, typer.Option(pattern=r"^[A-Z]{2}$")],
):
    print(f"{username} from {country}")


if __name__ == "__main__":
    app()

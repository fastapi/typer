from typing import Annotated

import typer


def complete_name():
    return ["Camila", "Carlos", "Sebastian"]


app = typer.Typer()


@app.command()
def main(
    name: Annotated[
        str,
        typer.Option(
            description="The name to say hi to.", autocompletion=complete_name
        ),
    ] = "World",
):
    print(f"Hello {name}")


if __name__ == "__main__":
    app()

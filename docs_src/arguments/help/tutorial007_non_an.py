import typer

app = typer.Typer()


@app.command()
def main(
    name: str = typer.Argument(..., description="Who to greet"),
    lastname: str = typer.Argument(
        "", description="The last name", rich_help_panel="Secondary Arguments"
    ),
    age: str = typer.Argument(
        "", description="The user's age", rich_help_panel="Secondary Arguments"
    ),
):
    """
    Say hi to 'name' very gently, like Dirk.
    """
    print(f"Hello {name}")


if __name__ == "__main__":
    app()

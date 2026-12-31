import typer

app = typer.Typer(rich_markup_mode="rich")


@app.command()
def create(
    username: str = typer.Argument(..., description="The username to create"),
    lastname: str = typer.Argument(
        "",
        description="The last name of the new user",
        rich_help_panel="Secondary Arguments",
    ),
    force: bool = typer.Option(False, description="Force the creation of the user"),
    age: int | None = typer.Option(
        None, description="The age of the new user", rich_help_panel="Additional Data"
    ),
    favorite_color: str | None = typer.Option(
        None,
        description="The favorite color of the new user",
        rich_help_panel="Additional Data",
    ),
):
    """
    [green]Create[/green] a new user. :sparkles:
    """
    print(f"Creating user: {username}")


@app.command(rich_help_panel="Utils and Configs")
def config(configuration: str):
    """
    [blue]Configure[/blue] the system. :gear:
    """
    print(f"Configuring the system with: {configuration}")


if __name__ == "__main__":
    app()

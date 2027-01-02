import typer

sub_app = typer.Typer()

variable = "Some text"


@sub_app.command()
def hello(
    name: str = "World", age: int = typer.Option(0, description="The age of the user")
):
    """
    Say Hello
    """


@sub_app.command()
def hi(
    user: str = typer.Argument("World", description="The name of the user to greet"),
):
    """
    Say Hi
    """


@sub_app.command()
def bye():
    """
    Say bye
    """


app = typer.Typer(description="Demo App", epilog="The end", rich_markup_mode=None)
app.add_typer(sub_app, name="sub")


@app.command()
def top():
    """
    Top command
    """

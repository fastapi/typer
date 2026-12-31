import typer

app = typer.Typer()


@app.command()
def main(
    name: str = typer.Argument("World", description="Who to greet", show_default=False),
):
    """
    Say hi to 'name' very gently, like Dirk.
    """
    print(f"Hello {name}")


if __name__ == "__main__":
    app()

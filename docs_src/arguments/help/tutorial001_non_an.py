import typer

app = typer.Typer()


@app.command()
def main(name: str = typer.Argument(..., description="The name of the user to greet")):
    print(f"Hello {name}")


if __name__ == "__main__":
    app()

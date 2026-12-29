import typer

app = typer.Typer()


@app.command()
def main(numbers: tuple[int, ...]):
    print(numbers)


if __name__ == "__main__":
    app()

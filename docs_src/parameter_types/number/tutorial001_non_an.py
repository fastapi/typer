import typer

app = typer.Typer()


@app.command()
def main(
    ID: int = typer.Argument(..., ge=0, le=1000),
    age: int = typer.Option(20, ge=18),
    score: float = typer.Option(0, le=100),
):
    print(f"ID is {ID}")
    print(f"--age is {age}")
    print(f"--score is {score}")


if __name__ == "__main__":
    app()

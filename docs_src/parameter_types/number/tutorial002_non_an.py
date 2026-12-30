import typer

app = typer.Typer()


@app.command()
def main(
    ID: int = typer.Argument(..., ge=0, le=1000),
    rank: int = typer.Option(0, le=10, clamp=True),
    score: float = typer.Option(0, ge=0, le=100, clamp=True),
):
    print(f"ID is {ID}")
    print(f"--rank is {rank}")
    print(f"--score is {score}")


if __name__ == "__main__":
    app()

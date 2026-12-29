import typer
from pydantic import UUID4

app = typer.Typer()


@app.command()
def main(user_id: UUID4):
    print(f"User ID is {user_id.hex}")


if __name__ == "__main__":
    app()

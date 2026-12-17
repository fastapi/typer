import sys

import typer

app = typer.Typer()
users_app = typer.Typer()
app.add_typer(users_app, name="users")


@app.command()
def hello() -> None:
    print("Hello")


@app.command()
def flag(force: bool = False) -> None:
    print(f"Force: {force}")


@users_app.command()
def create(name: str) -> None:
    print(f"Creating user: {name}")


if __name__ == "__main__":
    try:
        app()
    finally:
        for module in sys.modules:
            print(module)

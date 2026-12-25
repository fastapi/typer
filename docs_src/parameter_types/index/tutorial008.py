from typing import Annotated

import typer
from pydantic import EmailStr, SecretStr

app = typer.Typer()


@app.command()
def main(
    email: EmailStr,
    password: Annotated[SecretStr, typer.Option(prompt=True, hide_input=True)],
):
    print(f"Email: {email}")
    print(f"Password: {password}")


if __name__ == "__main__":
    app()

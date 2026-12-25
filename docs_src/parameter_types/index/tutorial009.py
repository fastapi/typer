import typer
from pydantic import Base64Bytes

app = typer.Typer()


@app.command()
def main(text: bytes, encoded: Base64Bytes):
    print(text)
    print(encoded)


if __name__ == "__main__":
    app()

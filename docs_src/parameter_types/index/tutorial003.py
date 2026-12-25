import typer
from pydantic import ByteSize, HttpUrl

app = typer.Typer()


@app.command()
def main(url: HttpUrl, max_size: ByteSize):
    print(f"Download up to {max_size} bytes from {url.host}")


if __name__ == "__main__":
    app()

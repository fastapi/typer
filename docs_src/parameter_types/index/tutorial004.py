import typer
from pydantic import AnyUrl, PostgresDsn

app = typer.Typer()


@app.command()
def main(source: AnyUrl, database: PostgresDsn):
    print(f"Reading from {source.host}")
    print(f"Writing to {database.hosts()[0]['host']}")


if __name__ == "__main__":
    app()

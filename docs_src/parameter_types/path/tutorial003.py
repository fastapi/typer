import typer
from pydantic import DirectoryPath, FilePath, NewPath

app = typer.Typer()


@app.command()
def main(config: FilePath, source: DirectoryPath, backup: NewPath):
    print(f"Backing up {source.name} to {backup.name} using {config.name}")


if __name__ == "__main__":
    app()

import typer
from pydantic import IPvAnyAddress, IPvAnyNetwork

app = typer.Typer()


@app.command()
def main(address: IPvAnyAddress, network: IPvAnyNetwork):
    print(address in network)


if __name__ == "__main__":
    app()

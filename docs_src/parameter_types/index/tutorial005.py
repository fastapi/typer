from ipaddress import IPv4Address, IPv4Network

import typer

app = typer.Typer()


@app.command()
def main(address: IPv4Address, network: IPv4Network):
    print(address in network)


if __name__ == "__main__":
    app()

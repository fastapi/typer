from ipaddress import IPv6Address, IPv6Network

import typer

app = typer.Typer()


@app.command()
def main(address: IPv6Address, network: IPv6Network):
    print(address in network)


if __name__ == "__main__":
    app()

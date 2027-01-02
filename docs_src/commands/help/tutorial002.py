import typer

app = typer.Typer()


@app.command(summary="Create a user.")
def create(username: str):
    """
    Create a new user with username.
    """
    print(f"Creating user: {username}")


@app.command(description="Delete a user with username.")
def delete(username: str):
    """
    Some internal utility function to delete.
    """
    print(f"Deleting user: {username}")


if __name__ == "__main__":
    app()

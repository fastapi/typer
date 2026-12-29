from datetime import date, datetime, time, timedelta

import typer

app = typer.Typer()


@app.command()
def main(day: date, start: time, duration: timedelta = timedelta(hours=1)):
    end = datetime.combine(day, start) + duration
    print(f"Ends at {end}")


if __name__ == "__main__":
    app()

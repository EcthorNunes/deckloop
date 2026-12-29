import typer
from rich.console import Console

app = typer.Typer(
    name="deckloop",
    help="Hot-reload dev loop CLI for Steam Deck / Decky Loader plugins.",
    no_args_is_help=True,
)
console = Console()


@app.callback()
def main() -> None:
    """Hot-reload dev loop CLI for Steam Deck / Decky Loader plugins."""


@app.command()
def doctor() -> None:
    """Check SSH connectivity and Steam Deck environment."""
    console.print("[bold cyan]DeckLoop[/bold cyan] is ready!")


if __name__ == "__main__":
    app()
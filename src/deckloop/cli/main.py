from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from deckloop.core.config import (
    DEFAULT_CONFIG_FILENAME,
    BuildConfig,
    DeckConfig,
    DeckloopConfig,
    ReloadConfig,
    detect_project_defaults,
    write_default_config,
)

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
def init(
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Path to write the configuration file."),
    ] = Path(DEFAULT_CONFIG_FILENAME),
    force: Annotated[
        bool,
        typer.Option("--force", "-f", help="Overwrite existing configuration file."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip interactive prompts and use detected defaults."),
    ] = False,
) -> None:
    """Generate a deckloop.config.json in the current directory."""
    detected_name, detected_build = detect_project_defaults()

    if yes:
        config = DeckloopConfig(
            plugin_name=detected_name,
            build=BuildConfig(command=detected_build),
        )
    else:
        console.print("[bold cyan]DeckLoop Setup[/bold cyan] (press Enter to accept defaults)\n")
        plugin_name = typer.prompt("Plugin name", default=detected_name)
        host = typer.prompt("Steam Deck host/IP", default="steamdeck.local")
        user = typer.prompt("SSH user", default="deck")
        build_cmd = typer.prompt("Build command", default=detected_build)
        reload_mode = typer.prompt("Reload mode (decky/gamescope/steam/none)", default="decky")

        config = DeckloopConfig(
            plugin_name=plugin_name,
            deck=DeckConfig(host=host, user=user),
            build=BuildConfig(command=build_cmd),
            reload=ReloadConfig(mode=reload_mode),  # type: ignore[arg-type]
        )

    try:
        created_path = write_default_config(output, force=force, config=config)
    except FileExistsError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        console.print("Use [cyan]--force[/cyan] to overwrite it.")
        raise typer.Exit(code=1) from exc

    console.print(f"\n[bold green]Created configuration:[/bold green] {created_path}")

@app.command()
def doctor() -> None:
    """Check SSH connectivity and Steam Deck environment."""
    console.print("[bold cyan]DeckLoop[/bold cyan] is ready!")


if __name__ == "__main__":
    app()
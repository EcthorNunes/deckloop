from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from deckloop.core.pipeline import run_deploy_pipeline
from deckloop.adapters.ssh import SSHAdapter
from deckloop.core.config import (
    DEFAULT_CONFIG_FILENAME,
    BuildConfig,
    DeckConfig,
    DeckloopConfig,
    ReloadConfig,
    detect_project_defaults,
    load_config,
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
def doctor(
    config_path: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to deckloop.config.json."),
    ] = Path(DEFAULT_CONFIG_FILENAME),
) -> None:
    """Check SSH connectivity and Steam Deck environment."""
    try:
        cfg = load_config(config_path)
    except (FileNotFoundError, ValueError) as exc:
        console.print(f"[bold red]Config error:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    with SSHAdapter(cfg.deck) as ssh:
        console.print(f"[bold cyan]Running diagnostics against {ssh.target}...[/bold cyan]\n")

        checks = [
            ("SSH connection", ssh.check_connection()),
            ("Decky Loader service (plugin_loader)", ssh.check_decky_service()),
            (f"Plugins dir ({cfg.deck.remote_plugins_dir})", ssh.check_plugins_dir()),
        ]

    all_ok = True
    for label, result in checks:
        if result.ok:
            detail = f" ({result.stdout})" if result.stdout else ""
            console.print(f"  [bold green]✔[/bold green] {label}{detail}")
        else:
            all_ok = False
            reason = result.stderr or result.stdout or f"exit code {result.returncode}"
            console.print(f"  [bold red]✖[/bold red] {label} — [dim]{reason}[/dim]")

    if not all_ok:
        raise typer.Exit(code=1)

    console.print("\n[bold green]All checks passed! Ready to deploy.[/bold green]")

@app.command()
def deploy(
    config_path: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to deckloop.config.json."),
    ] = Path(DEFAULT_CONFIG_FILENAME),
    mode: Annotated[
        str | None,
        typer.Option("--mode", "-m", help="Override reload mode (decky|gamescope|steam|none)."),
    ] = None,
    skip_build: Annotated[
        bool,
        typer.Option("--skip-build", help="Skip local build and package/upload existing output."),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Run build only and show what would be deployed."),
    ] = False,
) -> None:
    """Run a single deploy cycle: build -> atomic install -> reload."""
    try:
        cfg = load_config(config_path)
        if mode:
            cfg.reload.mode = mode  # type: ignore[assignment]
        run_deploy_pipeline(
            cfg,
            base_dir=config_path.resolve().parent,
            console=console,
            skip_build=skip_build,
            dry_run=dry_run,
        )
    except Exception as exc:
        console.print(f"\n[bold red]Deploy failed:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc


if __name__ == "__main__":
    app()
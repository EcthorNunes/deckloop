from __future__ import annotations

import shutil
import time
from pathlib import Path

from rich.console import Console

from deckloop.adapters.builder import run_build
from deckloop.adapters.installer import install_plugin_archive
from deckloop.adapters.reloader import trigger_reload
from deckloop.adapters.ssh import SSHAdapter
from deckloop.core.config import DeckloopConfig


def run_deploy_pipeline(
    cfg: DeckloopConfig,
    base_dir: Path,
    console: Console,
    skip_build: bool = False,
    dry_run: bool = False,
) -> None:
    """Execute Build -> Upload & Atomic Install -> Reload."""
    total_start = time.perf_counter()

    console.print(f"[bold magenta][1/3][/bold magenta] Building [cyan]{cfg.plugin_name}[/cyan]...")
    build_res = run_build(cfg.build, cfg.plugin_name, base_dir, skip_build=skip_build)
    console.print(
        f"  [green]✔[/green] Artifact ready: {build_res.artifact_path.name} "
        f"({build_res.duration_sec:.2f}s)"
    )

    if dry_run:
        console.print(
            f"\n[yellow]Dry-run:[/yellow] would upload [cyan]{build_res.artifact_path}[/cyan] "
            f"to {cfg.deck.user}@{cfg.deck.host} and reload ({cfg.reload.mode})."
        )
        return

    with SSHAdapter(cfg.deck) as ssh:
        try:
            console.print(
                f"[bold magenta][2/3][/bold magenta] Uploading & installing on {ssh.target}..."
            )
            target_dir = install_plugin_archive(
                ssh=ssh,
                deck=cfg.deck,
                plugin_name=cfg.plugin_name,
                local_zip_path=build_res.artifact_path,
                use_sudo=cfg.reload.use_sudo,
            )
            console.print(f"  [green]✔[/green] Installed to {target_dir}")

            console.print(f"[bold magenta][3/3][/bold magenta] Reloading ({cfg.reload.mode})...")
            trigger_reload(ssh, cfg.reload, cfg.plugin_name)
            console.print("  [green]✔[/green] Reload complete")
        finally:
            if build_res.is_temporary:
                shutil.rmtree(build_res.artifact_path.parent, ignore_errors=True)

    elapsed = time.perf_counter() - total_start
    console.print(f"\n[bold green]Deploy finished in {elapsed:.2f}s![/bold green]")

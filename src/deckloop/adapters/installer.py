from __future__ import annotations

from pathlib import Path

from deckloop.adapters.ssh import SSHAdapter
from deckloop.core.config import DeckConfig


class InstallError(RuntimeError):
    """Raised when uploading or installing a plugin package fails."""


def _escape_single_quotes(script: str) -> str:
    return script.replace("'", "'\\''")


def install_plugin_archive(
    ssh: SSHAdapter,
    deck: DeckConfig,
    plugin_name: str,
    local_zip_path: Path,
    use_sudo: bool = True,
) -> str:
    """Upload a plugin .zip via SFTP and perform an atomic swap on the Steam Deck."""
    staging = deck.remote_staging_dir.rstrip("/")
    remote_zip = f"{staging}/{local_zip_path.name}"
    extract_dir = f"{staging}/extracted"
    target_dir = f"{deck.remote_plugins_dir.rstrip('/')}/{plugin_name}"
    backup_dir = f"{staging}/{plugin_name}.bak"
    sudo = "sudo -n " if use_sudo else ""

    mkdir_res = ssh.run(f'mkdir -p "{staging}"')
    if not mkdir_res.ok:
        raise InstallError(f"Failed to create staging dir '{staging}': {mkdir_res.stderr}")

    upload_res = ssh.upload(local_zip_path, remote_zip)
    if not upload_res.ok:
        raise InstallError(f"Failed to upload '{local_zip_path.name}': {upload_res.stderr}")

    script = "\n".join(
        [
            "set -euo pipefail",
            f'rm -rf "{extract_dir}" "{backup_dir}"',
            f'mkdir -p "{extract_dir}"',
            f'unzip -oq "{remote_zip}" -d "{extract_dir}"',
            f'CONTENT_DIR="{extract_dir}"',
            f'TOP_ENTRIES=$(find "{extract_dir}" -mindepth 1 -maxdepth 1 | wc -l)',
            f'if [ "$TOP_ENTRIES" -eq 1 ] && [ -d "$(find "{extract_dir}" -mindepth 1 -maxdepth 1)" ]; then',
            f'  CONTENT_DIR="$(find "{extract_dir}" -mindepth 1 -maxdepth 1)"',
            "fi",
            f'mkdir -p "{deck.remote_plugins_dir}"',
            "restore_backup() {",
            f'  if [ -d "{backup_dir}" ] && [ ! -d "{target_dir}" ]; then',
            f'    mv "{backup_dir}" "{target_dir}" || true',
            "  fi",
            "}",
            "trap restore_backup ERR",
            f'if [ -d "{target_dir}" ]; then mv "{target_dir}" "{backup_dir}"; fi',
            f'mv "$CONTENT_DIR" "{target_dir}"',
            f'chown -R {deck.user}:{deck.user} "{target_dir}" || true',
            "trap - ERR",
            f'rm -rf "{extract_dir}" "{backup_dir}" "{remote_zip}"',
        ]
    )

    res = ssh.run_bash(script, sudo=use_sudo, timeout=30)
    if not res.ok:
        detail = res.stderr or res.stdout or f"exit code {res.returncode}"
        raise InstallError(f"Atomic install failed: {detail}")

    return target_dir

from __future__ import annotations

from collections.abc import Callable

from deckloop.adapters.ssh import SSHAdapter
from deckloop.core.config import ReloadConfig, ReloadMode


class ReloadError(RuntimeError):
    """Raised when reloading the target service on the Steam Deck fails."""


def _run_bash(ssh: SSHAdapter, script: str, sudo: bool = False, timeout: int = 30) -> None:
    res = ssh.run_bash(script, sudo=sudo, timeout=timeout)
    if not res.ok:
        detail = res.stderr or res.stdout or f"exit code {res.returncode}"
        raise ReloadError(detail)


def _reload_decky(ssh: SSHAdapter, cfg: ReloadConfig) -> None:
    timeout = cfg.graceful_timeout_sec
    script = "\n".join(
        [
            "set -euo pipefail",
            "systemctl restart plugin_loader.service",
            f"for i in $(seq 1 {timeout}); do",
            "  if systemctl is-active --quiet plugin_loader.service; then exit 0; fi",
            "  sleep 1",
            "done",
            'echo "Timed out waiting for plugin_loader.service to become active" >&2',
            "exit 1",
        ]
    )
    _run_bash(ssh, script, sudo=cfg.use_sudo, timeout=timeout + 15)


def _reload_gamescope(ssh: SSHAdapter, cfg: ReloadConfig) -> None:
    timeout = cfg.graceful_timeout_sec
    script = "\n".join(
        [
            "set -euo pipefail",
            "if pgrep -x steam >/dev/null 2>&1; then steam -shutdown || true; fi",
            "PIDS=$(pgrep -x gamescope || true)",
            'if [ -n "$PIDS" ]; then kill -TERM $PIDS || true; fi',
            f"for i in $(seq 1 {timeout}); do",
            "  if ! pgrep -x gamescope >/dev/null 2>&1; then exit 0; fi",
            "  sleep 1",
            "done",
            "pkill -KILL -x gamescope || true",
        ]
    )
    _run_bash(ssh, script, timeout=timeout + 15)


def _reload_steam(ssh: SSHAdapter, cfg: ReloadConfig) -> None:
    timeout = cfg.graceful_timeout_sec
    script = "\n".join(
        [
            "set -euo pipefail",
            "steam -shutdown || true",
            f"for i in $(seq 1 {timeout}); do",
            "  if ! pgrep -x steam >/dev/null 2>&1; then exit 0; fi",
            "  sleep 1",
            "done",
        ]
    )
    _run_bash(ssh, script, timeout=timeout + 15)


def _reload_none(ssh: SSHAdapter, cfg: ReloadConfig) -> None:
    return


RELOAD_STRATEGIES: dict[ReloadMode, Callable[[SSHAdapter, ReloadConfig], None]] = {
    "decky": _reload_decky,
    "gamescope": _reload_gamescope,
    "steam": _reload_steam,
    "none": _reload_none,
}


def trigger_reload(ssh: SSHAdapter, cfg: ReloadConfig, plugin_name: str) -> None:
    """Dispatch the configured reload strategy on the Steam Deck."""
    strategy = RELOAD_STRATEGIES.get(cfg.mode)
    if strategy is None:
        raise ReloadError(f"Unsupported reload mode: '{cfg.mode}'")

    if cfg.mode == "none":
        return

    if cfg.notify_decky:
        ssh.run(f'systemd-cat -t deckloop echo "[deckloop] Reloading {plugin_name}..."')

    strategy(ssh, cfg)

    if cfg.notify_decky:
        ssh.run(f'systemd-cat -t deckloop echo "[deckloop] {plugin_name} reloaded!"')
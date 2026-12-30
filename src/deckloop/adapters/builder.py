from __future__ import annotations

import subprocess
import tempfile
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

from deckloop.core.config import BuildConfig

DEFAULT_PACKAGE_ENTRIES = (
    "dist",
    "main.py",
    "plugin.json",
    "package.json",
    "LICENSE",
    "bin",
    "assets",
    "defaults",
    "py_modules",
)


@dataclass
class BuildResult:
    artifact_path: Path
    duration_sec: float
    is_temporary: bool = False


class BuildError(RuntimeError):
    """Raised when the local build or packaging step fails."""


def _find_latest_artifact(cwd: Path, pattern: str) -> Path | None:
    matches = [p for p in cwd.glob(pattern) if p.is_file()]
    if not matches:
        return None
    return max(matches, key=lambda p: p.stat().st_mtime)


def _package_plugin_dir(cwd: Path, plugin_name: str) -> Path:
    """Bundle standard Decky plugin files into a temporary zip archive."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="deckloop-"))
    zip_path = tmp_dir / f"{plugin_name}.zip"

    added = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for entry_name in DEFAULT_PACKAGE_ENTRIES:
            entry = cwd / entry_name
            if not entry.exists():
                continue

            if entry.is_file():
                zf.write(entry, arcname=f"{plugin_name}/{entry.name}")
                added += 1
            elif entry.is_dir():
                for file_path in entry.rglob("*"):
                    if file_path.is_file():
                        rel = file_path.relative_to(cwd)
                        zf.write(file_path, arcname=f"{plugin_name}/{rel.as_posix()}")
                        added += 1

    if added == 0:
        raise BuildError(
            f"No plugin files found to package in {cwd}. "
            "Expected at least 'dist/' and 'plugin.json'."
        )

    return zip_path


def run_build(
    build_cfg: BuildConfig,
    plugin_name: str,
    base_dir: Path,
    skip_build: bool = False,
) -> BuildResult:
    """Run local build command and return the ready-to-upload zip artifact."""
    cwd = (base_dir / build_cfg.cwd).resolve()
    start = time.perf_counter()

    if not skip_build:
        proc = subprocess.run(
            build_cfg.command,
            cwd=cwd,
            shell=True,
            check=False,
        )
        if proc.returncode != 0:
            raise BuildError(f"Build command failed with exit code {proc.returncode}.")

    artifact = _find_latest_artifact(cwd, build_cfg.artifact_glob)
    if artifact is not None:
        return BuildResult(
            artifact_path=artifact,
            duration_sec=time.perf_counter() - start,
            is_temporary=False,
        )

    zip_path = _package_plugin_dir(cwd, plugin_name)
    return BuildResult(
        artifact_path=zip_path,
        duration_sec=time.perf_counter() - start,
        is_temporary=True,
    )
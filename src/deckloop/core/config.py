from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

ReloadMode = Literal["decky", "gamescope", "steam", "none"]

DEFAULT_CONFIG_FILENAME = "deckloop.config.json"


@dataclass
class DeckConfig:
    host: str = "steamdeck.local"
    user: str = "deck"
    port: int = 22
    identity_file: str | None = None
    remote_plugins_dir: str = "/home/deck/homebrew/plugins"
    remote_staging_dir: str = "/tmp/deckloop"


@dataclass
class BuildConfig:
    command: str = "make build"
    artifact_glob: str = "out/*.zip"
    cwd: str = "."


@dataclass
class WatchConfig:
    paths: list[str] = field(
        default_factory=lambda: ["src", "main.py", "plugin.json", "package.json", "Makefile"]
    )
    ignored: list[str] = field(
        default_factory=lambda: ["node_modules", "dist", "out", ".git", "__pycache__"]
    )
    debounce_ms: int = 400


@dataclass
class ReloadConfig:
    mode: ReloadMode = "decky"
    graceful_timeout_sec: int = 10
    notify_decky: bool = True
    use_sudo: bool = True


@dataclass
class DeckloopConfig:
    plugin_name: str = "my-plugin"
    deck: DeckConfig = field(default_factory=DeckConfig)
    build: BuildConfig = field(default_factory=BuildConfig)
    watch: WatchConfig = field(default_factory=WatchConfig)
    reload: ReloadConfig = field(default_factory=ReloadConfig)


def write_default_config(
    target_path: Path | None = None,
    force: bool = False,
    config: DeckloopConfig | None = None,
) -> Path:
    """Write a deckloop.config.json file."""
    path = (target_path or Path(DEFAULT_CONFIG_FILENAME)).resolve()

    if path.exists() and not force:
        raise FileExistsError(f"Configuration file already exists: {path}")

    cfg = config or DeckloopConfig()
    path.write_text(json.dumps(asdict(cfg), indent=2) + "\n", encoding="utf-8")
    return path


def load_config(config_path: Path | None = None) -> DeckloopConfig:
    """Load and validate deckloop.config.json."""
    path = (config_path or Path(DEFAULT_CONFIG_FILENAME)).resolve()

    if not path.exists():
        raise FileNotFoundError(
            f"Configuration file not found at {path}. Run 'deckloop init' to create one."
        )

    raw = json.loads(path.read_text(encoding="utf-8"))

    deck_data = raw.get("deck", {})
    if deck_data.get("identity_file"):
        deck_data["identity_file"] = str(Path(deck_data["identity_file"]).expanduser())

    config = DeckloopConfig(
        plugin_name=raw.get("plugin_name", DeckloopConfig.plugin_name),
        deck=DeckConfig(**deck_data),
        build=BuildConfig(**raw.get("build", {})),
        watch=WatchConfig(**raw.get("watch", {})),
        reload=ReloadConfig(**raw.get("reload", {})),
    )

    if not config.deck.host:
        raise ValueError("Invalid configuration: 'deck.host' is required.")

    return config

def detect_project_defaults(cwd: Path | None = None) -> tuple[str, str]:
    """Detect plugin_name and build command from current directory."""
    base = (cwd or Path.cwd()).resolve()
    plugin_name = base.name
    build_cmd = "make build"

    plugin_json = base / "plugin.json"
    package_json = base / "package.json"

    if plugin_json.exists():
        try:
            data = json.loads(plugin_json.read_text(encoding="utf-8"))
            if data.get("name"):
                plugin_name = str(data["name"])
        except (json.JSONDecodeError, OSError):
            pass
    elif package_json.exists():
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
            if data.get("name"):
                plugin_name = str(data["name"])
        except (json.JSONDecodeError, OSError):
            pass

    if not (base / "Makefile").exists() and package_json.exists():
        build_cmd = "pnpm run build"

    return plugin_name, build_cmd
# DeckLoop

[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Status](https://img.shields.io/badge/status-in%20development-yellow)]()

**Hot-reload development loop CLI for Steam Deck / Decky Loader plugins.**

DeckLoop automates the repetitive build, transfer, atomic installation, and service reload cycle when developing Decky Loader plugins on a PC and testing them on a Steam Deck over SSH.

---

## How It Works

```text
[Local File Change] ──▶ [Build] ──▶ [SCP Transfer] ──▶ [Atomic Swap] ──▶ [Graceful Reload] ──▶ [Live Logs]
```

## Key Features

- **Automated Dev Loop:** Watches local source files with debounce and triggers the deployment pipeline automatically.
- **Atomic Plugin Installation:** Extracts and swaps plugin directories safely on the Steam Deck to avoid partial/corrupted deploys.
- **Graceful Reload Strategies:** Supports restarting `plugin_loader.service` (Decky), `gamescope`, or the Steam client without hard kills.
- **Live Telemetry & Logs:** Streams `journalctl` output from the Deck directly to your terminal.
- **Cross-Platform:** Runs on Windows (PowerShell), Linux, and macOS.

## CLI Commands

| Command | Description | Status |
| :--- | :--- | :--- |
| `deckloop doctor` | Validates SSH connectivity and Steam Deck environment | Implemented |
| `deckloop init` | Generates a default `deckloop.config.json` | Implemented |
| `deckloop deploy` | Runs a single build → sync → install → reload cycle | Implemented |
| `deckloop watch` | Watches local files and hot-reloads on change | Planned |
| `deckloop logs` | Streams real-time `plugin_loader.service` logs via SSH | Planned |

See [docs/commands.md](docs/commands.md) for full command reference, options, and examples.

## Architecture

DeckLoop uses a modular layered architecture separating CLI presentation, orchestration logic, and OS/network adapters:

```text
src/deckloop/
├── cli/         # Terminal interface and command definitions (Typer + Rich)
├── core/        # Configuration, pipeline orchestration, and file watcher
└── adapters/    # External integrations (SSH/SCP, build runner, reload strategies)
```

## Getting Started

### Prerequisites

- **Python 3.10+**
- **SSH access** enabled on your Steam Deck (passwordless SSH key authentication recommended)

### Local Development Setup

```bash
git clone [https://github.com/EcthorNunes/deckloop.git](https://github.com/EcthorNunes/deckloop.git)
cd deckloop
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -e ".[dev]"
```

### Quick Test

```bash
deckloop --help
deckloop doctor
```

## Roadmap

- [x] Project bootstrap and modular CLI structure (`Typer` + `Rich`)
- [x] Configuration loader and `deckloop init` (`deckloop.config.json`)
- [x] SSH/SCP transport adapter and real connectivity checks in `deckloop doctor`
- [x] Atomic plugin installation and reload strategies (`decky`, `gamescope`, `steam`)
- [ ] Local file watcher with debounce (`deckloop watch`)
- [ ] Live `journalctl` log streaming (`deckloop logs`)
- [ ] Multi-language support (i18n)

## License

This project is licensed under the **GNU General Public License v3.0**.

For full licensing details, including the mandatory notices, please refer to the [LICENSE](LICENSE) file.
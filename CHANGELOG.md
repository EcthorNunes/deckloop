# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0]

### Added
- Configuration loader (`core/config.py`) with dataclass validation for `deckloop.config.json`.
- Interactive `deckloop init` command with automatic project detection from `plugin.json` / `package.json` and `--yes` / `--force` flags.
- Local build & auto-packaging adapter (`adapters/builder.py`) supporting both pre-built `.zip` artifacts and Rollup/dist directory bundling.
- Atomic remote plugin installer (`adapters/installer.py`) via SFTP with backup and automatic rollback on failure.
- Reload strategies adapter (`adapters/reloader.py`) supporting `decky`, `gamescope`, `steam`, and `none` modes.
- Deploy pipeline (`core/pipeline.py`) and `deckloop deploy` command (`--mode`, `--skip-build`, `--dry-run`).
- `SSHAdapter.run_bash` with automatic `sudo -S` password forwarding using the active session password.
- CLI command reference documentation (`docs/commands.md`) and updated `README.md` command statuses.

### Changed
- Replaced `ssh`/`scp` subprocess wrapper in `adapters/ssh.py` with a persistent Paramiko SSH/SFTP adapter (`paramiko>=3.4.0`), supporting key-based authentication with automatic one-time password prompt fallback.

### Fixed
- Fixed missing `load_config` import in `cli/main.py` for the `deckloop doctor` command.
- Triggered password prompt in `SSHAdapter` when Paramiko raises `No authentication methods available` (e.g., when no local SSH keys are present).
- Removed unused `sudo` variable in `adapters/installer.py` and resolved Ruff lint/import issues across `src/`.

## [0.1.0]

### Added
- Initial project bootstrap with modular architecture (`cli/`, `core/`, `adapters/`).
- Base CLI entrypoint using Typer and Rich (`deckloop --help`, stub `deckloop doctor`).
- Project documentation (`README.md`) and GPL-3.0 license.
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Configuration loader (`core/config.py`) with dataclass validation for `deckloop.config.json`.
- Interactive `deckloop init` command with automatic project detection from `plugin.json` / `package.json` and `--yes` / `--force` flags.

## [0.1.0]

### Added
- Initial project bootstrap with modular architecture (`cli/`, `core/`, `adapters/`).
- Base CLI entrypoint using Typer and Rich (`deckloop --help`, stub `deckloop doctor`).
- Project documentation (`README.md`) and GPL-3.0 license.
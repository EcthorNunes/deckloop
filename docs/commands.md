# DeckLoop CLI Commands

Complete reference for all `deckloop` commands, options, and reload strategies.

---

## `deckloop init`

Generates a `deckloop.config.json` file in the current directory.

By default, `init` inspects the current folder for `plugin.json` or `package.json` to auto-detect `plugin_name` and the local build command (`pnpm run build` when `package.json` is present without a `Makefile`, or `make build` otherwise), then prompts you interactively for the Steam Deck host/IP, SSH user, and reload mode.

### Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <path>` | `-o` | `deckloop.config.json` | Path where the configuration file will be written. |
| `--force` | `-f` | `false` | Overwrite an existing configuration file. |
| `--yes` | `-y` | `false` | Skip interactive prompts and use auto-detected defaults. |

### Examples

```bash
# Interactive setup inside your plugin directory
deckloop init

# Non-interactive setup using detected defaults
deckloop init --yes

# Overwrite an existing config
deckloop init --force
```

---

## `deckloop doctor`

Validates SSH connectivity and the Steam Deck environment before deploying.

### Checks Performed

1. **SSH connection**: connects to `deck.host` as `deck.user` (tries SSH keys/agent first; prompts once for the SSH password if no key is configured).
2. **Decky Loader service**: runs `systemctl is-active plugin_loader.service` to verify Decky Loader is running.
3. **Plugins directory**: verifies that `deck.remote_plugins_dir` (default `/home/deck/homebrew/plugins`) exists on the Deck.

### Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--config <path>` | `-c` | `deckloop.config.json` | Path to `deckloop.config.json`. |

### Example

```bash
deckloop doctor
```

---

## `deckloop deploy`

Runs a single end-to-end deployment cycle:

1. **Build**: executes `build.command` locally. If `build.artifact_glob` matches a `.zip` file, it uses the newest match; otherwise, it automatically packages standard plugin files (`dist/`, `main.py`, `plugin.json`, `package.json`, `LICENSE`, `bin/`, `assets/`, `defaults/`, `py_modules/`) into a temporary `.zip`.
2. **Upload & Atomic Install**: uploads the `.zip` to `deck.remote_staging_dir` via SFTP, extracts it, moves any existing plugin directory to a `.bak` backup, swaps the new version into `deck.remote_plugins_dir/<plugin_name>`, and restores the backup automatically if anything fails.
3. **Reload**: restarts the configured target on the Steam Deck (`decky`, `gamescope`, `steam`, or `none`). If `reload.use_sudo` is enabled, `sudo -S` reuses the session password automatically.

### Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--config <path>` | `-c` | `deckloop.config.json` | Path to `deckloop.config.json`. |
| `--mode <mode>` | `-m` | *(from config)* | Override reload mode (`decky`, `gamescope`, `steam`, `none`). |
| `--skip-build` | | `false` | Skip the local build command and package/upload existing output. |
| `--dry-run` | | `false` | Run the local build/packaging step only and print what would be deployed. |

### Reload Modes

| Mode | What It Restarts | Impact | When to Use |
| :--- | :--- | :--- | :--- |
| `decky` | `plugin_loader.service` | Fast (~2–5s), no game/UI interruption | Default for most plugin backend/frontend changes. |
| `steam` | Steam client (`steam -shutdown`) | Medium (~10–15s) | When CEF/UI state is cached and `decky` reload isn't enough. |
| `gamescope` | Steam + `gamescope` compositor | Heavy (~20–30s, shows boot video) | Full Gaming Mode session reset. |
| `none` | Nothing | Instant | Only sync files without restarting anything. |

### Examples

```bash
# Standard deploy using deckloop.config.json
deckloop deploy

# Test build and packaging without touching the Steam Deck
deckloop deploy --dry-run

# Deploy already-built output without restarting anything
deckloop deploy --skip-build --mode none
```

# dotfile-linker-cli

Symlink your dotfiles to the right places with zero friction.

Manage your dotfiles (`.bashrc`, `.vimrc`, `.gitconfig`, etc.) from a single
centralized directory. dotfile-linker creates symlinks so the real files live
in your dotfile repo while programs see them at the expected locations.

## Quick start

```bash
# 1. Clone or place your dotfiles in ~/.dotfiles
mkdir -p ~/.dotfiles
cp ~/.bashrc ~/.dotfiles/bashrc          # name with or without leading dot

# 2. Link everything
python3 dotfile-linker.py link

# 3. Check status
python3 dotfile-linker.py status
```

## Usage

```
python3 dotfile-linker.py <command> [options]
```

### Commands

| Command   | Description                              |
|-----------|------------------------------------------|
| `link`    | Create symlinks from dotfile dir to `~`  |
| `unlink`  | Remove symlinks and restore backups      |
| `status`  | Show current symlink status for all files|
| `list`    | List available dotfiles and link state   |

### Options

| Flag              | Description                                          |
|-------------------|------------------------------------------------------|
| `-d, --dotfile-dir PATH` | Source directory (default: `~/.dotfiles`)    |
| `-n, --dry-run`   | Show what would be done without changing anything    |
| `-f, --force`     | Overwrite existing files by backing them up first    |
| `-p, --pattern PATTERN` | Glob pattern to filter dotfiles by name (default: `*`) |
| `-V, --version`   | Print version and exit                               |

### Examples

```bash
# Link all dotfiles found in ~/.dotfiles
python3 dotfile-linker.py link

# Link only .vimrc (source can be named vimrc or .vimrc)
python3 dotfile-linker.py link vimrc

# Dry-run to preview changes
python3 dotfile-linker.py link --dry-run

# Force link — backs up any existing ~/.bashrc first
python3 dotfile-linker.py link bashrc --force

# Use a custom dotfile directory
python3 dotfile-linker.py -d ~/projects/my-dots status

# Link only shell-related configs
python3 dotfile-linker.py link --pattern '*shrc'

# Link only editor configs
python3 dotfile-linker.py link --pattern '*.vim'

# Use a pattern with status check
python3 dotfile-linker.py status --pattern 'git*'

# Remove all symlinks and restore backed-up originals
python3 dotfile-linker.py unlink

# Check what is currently linked
python3 dotfile-linker.py status
```

## How it works

1. The tool scans the source directory (`~/.dotfiles` by default) for files.
   You can filter which files are discovered using the `--pattern` flag with
   standard glob syntax (e.g., `*shrc`, `*.vim`, `git*`).
2. Each file is mapped to a target in your home directory:
   - Files starting with `.` (e.g. `.bashrc`) link to `~/.bashrc`.
   - Files without a leading dot (e.g. `bashrc`) also link to `~/.bashrc`.
3. `link` creates symlinks at each target pointing back to the source file.
4. `unlink` removes the symlinks. If a backup exists (created by `--force`),
   it restores the original file.
5. `--force` backs up any existing file at the target location before linking.
   Backups are named `<filename>.dotfile-backup`.

## Directory layout

```
~/.dotfiles/
├── bashrc          → will link to ~/.bashrc
├── .vimrc          → will link to ~/.vimrc
├── gitconfig       → will link to ~/.gitconfig
└── config/
    └── nvim/       → will link to ~/.config/nvim (if named .config)
```

## Installation

No installation required — just run the script with Python 3.6+.

```bash
git clone <your-repo>
cd dotfile-linker-cli
python3 dotfile-linker.py --help
```

Make it executable for convenience:

```bash
chmod +x dotfile-linker.py
./dotfile-linker.py link
```

## Requirements

- Python 3.6 or later
- Standard library only — no third-party dependencies

## License

MIT

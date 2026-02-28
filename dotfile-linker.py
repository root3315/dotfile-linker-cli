#!/usr/bin/env python3
"""dotfile-linker: Symlink your dotfiles to the right places with zero friction."""

import argparse
import fnmatch
import os
import shutil
import sys
from pathlib import Path

VERSION = "1.0.0"
DEFAULT_SOURCE_DIR = Path.home() / ".dotfiles"
BACKUP_SUFFIX = "dotfile-backup"
DEFAULT_NAME_PATTERN = "*"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="dotfile-linker",
        description="Symlink your dotfiles to the right places with zero friction.",
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"%(prog)s {VERSION}"
    )
    parser.add_argument(
        "-d",
        "--dotfile-dir",
        type=Path,
        default=DEFAULT_SOURCE_DIR,
        help=f"Path to the dotfiles source directory (default: {DEFAULT_SOURCE_DIR})",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Show what would be done without making changes",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Overwrite existing files by backing them up first",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    link_p = sub.add_parser("link", help="Create symlinks from dotfile dir to ~")
    link_p.add_argument(
        "files",
        nargs="*",
        help="Specific dotfiles to link (default: all found in dotfile dir)",
    )
    link_p.add_argument(
        "-p",
        "--pattern",
        type=str,
        default=DEFAULT_NAME_PATTERN,
        help=f"Glob pattern to filter dotfiles by name (default: '{DEFAULT_NAME_PATTERN}', matches all)",
    )

    unlink_p = sub.add_parser("unlink", help="Remove symlinks and restore backups if any")
    unlink_p.add_argument(
        "files",
        nargs="*",
        help="Specific dotfiles to unlink (default: all found in dotfile dir)",
    )
    unlink_p.add_argument(
        "-p",
        "--pattern",
        type=str,
        default=DEFAULT_NAME_PATTERN,
        help=f"Glob pattern to filter dotfiles by name (default: '{DEFAULT_NAME_PATTERN}', matches all)",
    )

    status_p = sub.add_parser("status", help="Show current symlink status")
    status_p.add_argument(
        "-p",
        "--pattern",
        type=str,
        default=DEFAULT_NAME_PATTERN,
        help=f"Glob pattern to filter dotfiles by name (default: '{DEFAULT_NAME_PATTERN}', matches all)",
    )

    list_p = sub.add_parser("list", help="List dotfiles available for linking")
    list_p.add_argument(
        "-p",
        "--pattern",
        type=str,
        default=DEFAULT_NAME_PATTERN,
        help=f"Glob pattern to filter dotfiles by name (default: '{DEFAULT_NAME_PATTERN}', matches all)",
    )

    return parser.parse_args(argv)


def discover_dotfiles(source_dir, pattern=DEFAULT_NAME_PATTERN):
    """Return a dict mapping {target_path: source_path} for every file in source_dir matching the pattern."""
    mapping = {}
    if not source_dir.is_dir():
        return mapping
    for entry in sorted(source_dir.iterdir()):
        if not fnmatch.fnmatch(entry.name, pattern):
            continue
        if entry.name.startswith("."):
            target = Path.home() / entry.name
        else:
            target = Path.home() / f".{entry.name}"
        mapping[target] = entry
    return mapping


def filter_selected(mapping, selected_names):
    """Narrow mapping to only the named files provided by the user."""
    if not selected_names:
        return mapping
    result = {}
    for name in selected_names:
        src = Path(name).expanduser().resolve()
        matched = False
        for target, source in mapping.items():
            if source.resolve() == src or source.name == name or target.name == name:
                result[target] = source
                matched = True
                break
        if not matched:
            print(f"  warning: no dotfile found matching '{name}'", file=sys.stderr)
    return result


def backup_existing(path):
    """Move an existing file/directory to <path>.dotfile-backup."""
    backup = path.with_name(path.name + f".{BACKUP_SUFFIX}")
    if backup.exists():
        shutil.rmtree(backup) if backup.is_dir() else backup.unlink()
    if path.is_dir():
        shutil.move(str(path), str(backup))
    else:
        shutil.move(str(path), str(backup))
    return backup


def link_dotfiles(mapping, force=False, dry_run=False):
    """Create symlinks for every target -> source in mapping."""
    created = 0
    skipped = 0
    errors = 0

    for target, source in mapping.items():
        if not source.exists():
            print(f"  [SKIP] {source} does not exist", file=sys.stderr)
            skipped += 1
            continue

        if target.is_symlink():
            existing_target = target.resolve()
            if existing_target == source.resolve():
                print(f"  [OK]   {target} -> {source}")
                created += 1
                continue
            print(f"  [LINK] {target} -> {source} (replaces old link)")
            if not dry_run:
                target.unlink()
                target.symlink_to(source)
            created += 1
            continue

        if target.exists():
            if not force:
                print(
                    f"  [SKIP] {target} already exists (use --force to overwrite)",
                    file=sys.stderr,
                )
                skipped += 1
                continue
            print(f"  [BACKUP] {target} -> {target}.{BACKUP_SUFFIX}")
            if not dry_run:
                backup_existing(target)
            print(f"  [LINK]   {target} -> {source}")
            if not dry_run:
                target.symlink_to(source)
            created += 1
            continue

        print(f"  [LINK] {target} -> {source}")
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source)
        created += 1

    action = "Would create" if dry_run else "Created"
    print(f"\n{action} {created} symlink(s), {skipped} skipped, {errors} error(s).")
    return created, skipped, errors


def unlink_dotfiles(mapping, dry_run=False):
    """Remove symlinks at target paths and restore backups when available."""
    removed = 0
    restored = 0

    for target, source in mapping.items():
        backup = target.with_name(target.name + f".{BACKUP_SUFFIX}")

        if target.is_symlink():
            print(f"  [UNLINK] {target}")
            if not dry_run:
                target.unlink()
            removed += 1
        elif target.exists():
            print(f"  [WARN] {target} exists but is not a symlink -- leaving it", file=sys.stderr)
            continue
        else:
            print(f"  [SKIP] {target} does not exist")
            continue

        if backup.exists():
            print(f"  [RESTORE] {backup} -> {target}")
            if not dry_run:
                shutil.move(str(backup), str(target))
            restored += 1

    action = "Would remove" if dry_run else "Removed"
    print(f"\n{action} {removed} symlink(s), {restored} backup(s) restored.")
    return removed, restored


def show_status(mapping):
    """Print a summary table of each dotfile's symlink state."""
    if not mapping:
        print("No dotfiles found in source directory.")
        return

    print(f"{'Target':<50} {'Source':<50} {'Status'}")
    print("-" * 130)

    linked = 0
    missing_source = 0
    not_linked = 0

    for target, source in mapping.items():
        if not source.exists():
            print(f"{str(target):<50} {str(source):<50} MISSING SOURCE")
            missing_source += 1
        elif target.is_symlink() and target.resolve() == source.resolve():
            print(f"{str(target):<50} {str(source):<50} LINKED")
            linked += 1
        elif target.is_symlink():
            print(f"{str(target):<50} {str(source):<50} LINKED (different target)")
            not_linked += 1
        elif target.exists():
            print(f"{str(target):<50} {str(source):<50} EXISTS (not a symlink)")
            not_linked += 1
        else:
            print(f"{str(target):<50} {str(source):<50} NOT LINKED")
            not_linked += 1

    print(f"\nSummary: {linked} linked, {not_linked} not linked, {missing_source} missing source")


def list_dotfiles(mapping):
    """Print available dotfiles in a clean format."""
    if not mapping:
        print("No dotfiles found in source directory.")
        return

    print(f"{'Source file':<50} {'Would link to'}")
    print("-" * 100)
    for target, source in sorted(mapping.items(), key=lambda x: x[1].name):
        marker = "*" if target.is_symlink() and target.resolve() == source.resolve() else " "
        print(f"[{marker}] {str(source):<50} {target}")

    linked = sum(1 for t, s in mapping.items() if t.is_symlink() and t.resolve() == s.resolve())
    print(f"\n{linked}/{len(mapping)} already linked.")


def main():
    args = parse_args()
    source_dir = args.dotfile_dir.expanduser().resolve()

    if args.command in ("link", "unlink", "status", "list"):
        mapping = discover_dotfiles(source_dir, pattern=args.pattern)

    if args.command == "link":
        selected = filter_selected(mapping, args.files)
        if not selected:
            print("No dotfiles to link.", file=sys.stderr)
            sys.exit(1)
        link_dotfiles(selected, force=args.force, dry_run=args.dry_run)

    elif args.command == "unlink":
        selected = filter_selected(mapping, args.files)
        if not selected:
            print("No dotfiles to unlink.", file=sys.stderr)
            sys.exit(1)
        unlink_dotfiles(selected, dry_run=args.dry_run)

    elif args.command == "status":
        show_status(mapping)

    elif args.command == "list":
        list_dotfiles(mapping)


if __name__ == "__main__":
    main()

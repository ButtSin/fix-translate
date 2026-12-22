#!/usr/bin/env python3
"""Install, test, or restore the supported Russian Repentance+ data patch."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import patch_exe_ru  # noqa: E402
import repack_ru  # noqa: E402


ARCHIVE_ORIGINAL = repack_ru.EXPECTED_SOURCE
ARCHIVE_PATCHED = repack_ru.EXPECTED_OUTPUT
EXE_ORIGINAL = "c8337b957b7805aee1eac0c49cc7a8ea7ba2e195c7f84a0ab41051406df9426a"
EXE_PATCHED = "6a910320a43763b2a1f9033a0125b89788c52b7effbe25492abfa28990573f39"
BACKUP_DIR = ROOT / "backups"
STATE_PATH = BACKUP_DIR / "patch-state.json"


def digest(path: Path) -> str:
    return repack_ru.sha256(path)


def ensure_game_closed() -> None:
    if os.name != "nt":
        return
    result = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq isaac-ng.exe", "/NH"],
        capture_output=True, text=True, check=False,
    )
    if "isaac-ng.exe" in result.stdout.lower():
        raise SystemExit("Close The Binding of Isaac completely before applying or restoring the patch.")


def replace_file(source: Path, destination: Path) -> None:
    temporary = destination.with_name(destination.name + ".russian-patch-new")
    shutil.copy2(source, temporary)
    os.replace(temporary, destination)


def build_outputs(
    archive_in: Path,
    temporary_dir: Path,
    *,
    dev: bool = False,
) -> tuple[Path, Path, str, str]:
    archive_out = temporary_dir / "afterbirthp.ru.a"
    exe_out = temporary_dir / "isaac-ng.ru.exe"
    print("Repacking afterbirthp.a (two entries replaced)...")
    repack_ru.repack(archive_in, archive_out, allow_unpinned=dev)
    print("Building patched isaac-ng.exe...")
    patch_exe_ru.apply_patch(archive_in.parent.parent.parent / "isaac-ng.exe", exe_out)
    archive_digest = digest(archive_out)
    exe_digest = digest(exe_out)
    if exe_digest != EXE_PATCHED:
        raise SystemExit(
            "The built executable has an unexpected SHA-256.\n"
            f"Expected: {EXE_PATCHED}\nActual:   {exe_digest}"
        )
    if archive_digest != ARCHIVE_PATCHED and not dev:
        raise SystemExit(
            "The built archive has an unexpected SHA-256.\n"
            f"Expected: {ARCHIVE_PATCHED}\nActual:   {archive_digest}"
        )
    return archive_out, exe_out, archive_digest, exe_digest


def apply(game_dir: Path, *, dev: bool = False) -> None:
    ensure_game_closed()
    archive = game_dir / "resources" / "packed" / "afterbirthp.a"
    executable = game_dir / "isaac-ng.exe"
    if not archive.is_file() or not executable.is_file():
        raise SystemExit("The selected directory is not a supported Isaac installation")

    archive_hash, exe_hash = digest(archive), digest(executable)
    if archive_hash == ARCHIVE_PATCHED and exe_hash == EXE_PATCHED:
        print("The Russian patch is already installed. Nothing to do.")
        return
    if archive_hash != ARCHIVE_ORIGINAL or exe_hash != EXE_ORIGINAL:
        raise SystemExit(
            "This game build is not supported or one file was changed independently.\n"
            f"afterbirthp.a: {archive_hash}\nisaac-ng.exe: {exe_hash}\n"
            "Run restore first if a previous patch or test build is still installed."
        )

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    archive_backup = BACKUP_DIR / "afterbirthp.a.original"
    exe_backup = BACKUP_DIR / "isaac-ng.exe.original"
    for backup, source, expected in (
        (archive_backup, archive, ARCHIVE_ORIGINAL),
        (exe_backup, executable, EXE_ORIGINAL),
    ):
        if backup.exists() and digest(backup) != expected:
            raise SystemExit(
                f"Existing backup does not match the supported original game build: {backup}\n"
                "If the game was updated, remove or rename the backups folder and try again."
            )
        if not backup.exists():
            shutil.copy2(source, backup)

    with tempfile.TemporaryDirectory(prefix="isaac-ru-patch-") as td:
        archive_out, exe_out, archive_digest, exe_digest = build_outputs(
            archive,
            Path(td),
            dev=dev,
        )
        try:
            replace_file(archive_out, archive)
            replace_file(exe_out, executable)
        except Exception:
            replace_file(archive_backup, archive)
            replace_file(exe_backup, executable)
            raise

    state = {
        "archiveOriginalSha256": ARCHIVE_ORIGINAL,
        "archivePatchedSha256": archive_digest,
        "exeOriginalSha256": EXE_ORIGINAL,
        "exePatchedSha256": exe_digest,
        "dev": dev,
    }
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    if dev:
        print("DEV build installed. The final archive SHA-256 is not pinned.")
        print("Test in game, then run restore before applying another test build.")
    else:
        print("Russian patch installed and verified.")
    print(f"Backups: {BACKUP_DIR}")


def restore(game_dir: Path) -> None:
    ensure_game_closed()
    archive_backup = BACKUP_DIR / "afterbirthp.a.original"
    exe_backup = BACKUP_DIR / "isaac-ng.exe.original"
    if not archive_backup.is_file() or not exe_backup.is_file():
        raise SystemExit("Original backups were not found in the package's backups folder")
    if digest(archive_backup) != ARCHIVE_ORIGINAL or digest(exe_backup) != EXE_ORIGINAL:
        raise SystemExit(
            "The backup does not match the supported original game build; restoration stopped.\n"
            "If the game was updated, use Steam's Verify integrity of game files instead."
        )
    replace_file(archive_backup, game_dir / "resources" / "packed" / "afterbirthp.a")
    replace_file(exe_backup, game_dir / "isaac-ng.exe")
    STATE_PATH.unlink(missing_ok=True)
    print("Original afterbirthp.a and isaac-ng.exe restored and verified.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    apply_parser = sub.add_parser("apply", help="install the Russian data patch")
    apply_parser.add_argument("game_dir", type=Path)
    apply_parser.add_argument(
        "--dev",
        action="store_true",
        help=(
            "skip only the final archive SHA pin for local translation testing; "
            "keep source checks, archive checks, exe validation, backups, and rollback"
        ),
    )
    restore_parser = sub.add_parser("restore", help="restore original game files")
    restore_parser.add_argument("game_dir", type=Path)
    args = parser.parse_args()
    game_dir = args.game_dir.resolve()
    if args.action == "apply":
        apply(game_dir, dev=args.dev)
    else:
        restore(game_dir)


if __name__ == "__main__":
    main()

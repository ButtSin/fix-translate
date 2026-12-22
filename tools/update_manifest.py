#!/usr/bin/env python3
"""Update or check manifest.json for the files shipped in the package."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
DEFAULT_FORMAT = "russian-repentance-plus-package-v1"
DEFAULT_TARGET = "Repentance+ 1.9.7.20.J514 / Steam 26934614"

PACKAGE_FILES = (
    "README.md",
    "docs/MAINTAINER.md",
    "licenses/LICENSE",
    "patches/isaac-ng.ru.patch.json",
    "tools/archive.py",
    "tools/extract_source.py",
    "tools/install.bat",
    "tools/install_ru.py",
    "tools/patch_exe_ru.py",
    "tools/repack_ru.py",
    "tools/restore.bat",
    "tools/translator.bat",
    "tools/translator_gui.ps1",
    "tools/update_manifest.py",
    "tools/validate_ru.py",
    "translation/info_display.ru.xml",
    "translation/items-id-name.md",
    "translation/stringtable_pc.ru.sta",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_manifest() -> dict:
    existing: dict = {}
    if MANIFEST_PATH.is_file():
        try:
            existing = json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Cannot read {MANIFEST_PATH.name}: {exc}") from exc

    files = []
    for relative in PACKAGE_FILES:
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"Package file is missing: {relative}")
        files.append(
            {
                "path": relative,
                "size": path.stat().st_size,
                "sha256": sha256(path),
            }
        )

    return {
        "format": existing.get("format", DEFAULT_FORMAT),
        "target": existing.get("target", DEFAULT_TARGET),
        "files": files,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify manifest.json without rewriting it",
    )
    args = parser.parse_args()

    desired = build_manifest()
    if args.check:
        if not MANIFEST_PATH.is_file():
            print("manifest.json is missing; run: py tools\\update_manifest.py", file=sys.stderr)
            return 1
        try:
            current = json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            print(f"manifest.json is invalid JSON: {exc}", file=sys.stderr)
            return 1
        if current != desired:
            print(
                "manifest.json is out of date; run: py tools\\update_manifest.py",
                file=sys.stderr,
            )
            return 1
        print(f"manifest.json: OK ({len(desired['files'])} files)")
        return 0

    text = json.dumps(desired, ensure_ascii=False, indent=4) + "\n"
    with MANIFEST_PATH.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
    print(f"Updated manifest.json ({len(desired['files'])} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

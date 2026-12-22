#!/usr/bin/env python3
"""Repack only the two Russian resources into a new version-2 archive."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_TOOL = Path(__file__).with_name("archive.py")
EXPECTED_SOURCE = "28a3c1638f90a9902d374be01bd2acbdbb39e4e5655ee83f859d38ad831c8e79"
EXPECTED_OUTPUT = "f14497ff20e4df9b3ece05ad5eba1d995af01478292432f9164c92e7d1a68d49"
KEYS = {
    (0x4993D72F, 0xA8B1EF6E): "info_display.ru.xml",
    (0xDAE04616, 0x14284C8D): "stringtable_pc.ru.sta",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_archive_module():
    spec = importlib.util.spec_from_file_location("isaac_archive", ARCHIVE_TOOL)
    if spec is None or spec.loader is None:
        raise SystemExit("Bundled archive.py could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def verify_target_entries(archive_path: Path) -> None:
    module = load_archive_module()
    with module.Archive(str(archive_path)) as archive:
        if archive.version != 2 or archive.count != 10353:
            raise SystemExit("Unexpected archive version or entry count")
        for key, filename in KEYS.items():
            entry = archive.by_key[key]
            data = archive.decode(entry)
            ok, computed = archive.verify(entry)
            if not ok:
                raise SystemExit(f"Checksum mismatch for {key}: {computed:08x} != {entry.x:08x}")
            if len(data) != entry.size:
                raise SystemExit(f"Decoded-size mismatch for {filename}")
            print(f"  {filename}: decoded={len(data)}, checksum=0x{computed:08x}, verified")


def repack(source: Path, destination: Path, *, allow_unpinned: bool = False) -> None:
    digest = sha256(source)
    if digest != EXPECTED_SOURCE:
        raise SystemExit(
            "Unsupported afterbirthp.a.\n"
            f"Expected SHA-256: {EXPECTED_SOURCE}\nActual SHA-256:   {digest}"
        )
    source = source.resolve()
    destination = destination.resolve()
    translation = ROOT / "translation"
    replacements = {
        "4993d72f-a8b1ef6e": str((translation / "info_display.ru.xml").resolve()),
        "dae04616-14284c8d": str((translation / "stringtable_pc.ru.sta").resolve()),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as f:
        json.dump(replacements, f)
        map_path = Path(f.name)
    try:
        subprocess.run(
            [sys.executable, str(ARCHIVE_TOOL), "repack", str(source), str(destination),
             "--replace-json", str(map_path), "--version", "2", "--level", "9", "--mode", "auto"],
            check=True,
        )
    finally:
        map_path.unlink(missing_ok=True)

    verify_target_entries(destination)
    output_digest = sha256(destination)
    if output_digest != EXPECTED_OUTPUT:
        if not allow_unpinned:
            raise SystemExit(
                "Repacked archive hash differs from the tested build.\n"
                f"Expected: {EXPECTED_OUTPUT}\nActual:   {output_digest}\n"
                "For a local test build, rerun with --allow-unpinned."
            )
        print(f"WARNING: unpinned build. Output SHA-256: {output_digest}")
    else:
        print(f"Verified output SHA-256: {output_digest}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="original afterbirthp.a")
    parser.add_argument("destination", type=Path, help="output archive")
    parser.add_argument(
        "--allow-unpinned",
        action="store_true",
        help="allow an output hash different from EXPECTED_OUTPUT for local translation testing",
    )
    args = parser.parse_args()
    repack(args.source, args.destination, allow_unpinned=args.allow_unpinned)


if __name__ == "__main__":
    main()

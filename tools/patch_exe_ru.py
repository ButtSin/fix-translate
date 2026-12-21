#!/usr/bin/env python3
"""Apply the Russian dynamic-stat labels to an original Isaac executable."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATCH = ROOT / "patches" / "isaac-ng.ru.patch.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def apply_patch(source: Path, destination: Path, patch_path: Path = DEFAULT_PATCH) -> None:
    spec = json.loads(patch_path.read_text(encoding="utf-8"))
    original = source.read_bytes()
    digest = sha256(original)
    if digest != spec["originalSha256"]:
        raise SystemExit(
            "Unsupported isaac-ng.exe.\n"
            f"Expected SHA-256: {spec['originalSha256']}\n"
            f"Actual SHA-256:   {digest}"
        )

    result = bytearray(original)
    for offset, replacement_hex in spec["edits"]:
        replacement = bytes.fromhex(replacement_hex)
        if offset < 0 or offset + len(replacement) > len(result):
            raise SystemExit(f"Patch range is outside the executable: {offset}")
        result[offset : offset + len(replacement)] = replacement

    patched_digest = sha256(result)
    if patched_digest != spec["patchedSha256"]:
        raise SystemExit(
            "The patched executable did not match the expected SHA-256.\n"
            f"Expected: {spec['patchedSha256']}\nActual:   {patched_digest}"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="original isaac-ng.exe")
    parser.add_argument("destination", type=Path, help="output executable")
    parser.add_argument("--patch", type=Path, default=DEFAULT_PATCH)
    args = parser.parse_args()
    apply_patch(args.source, args.destination, args.patch)
    print(f"Patched executable written to: {args.destination}")


if __name__ == "__main__":
    main()

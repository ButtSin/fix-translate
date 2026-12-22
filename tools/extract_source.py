#!/usr/bin/env python3
"""Extract original reference resources from a supported afterbirthp.a."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from archive import Archive
from repack_ru import EXPECTED_OUTPUT, EXPECTED_SOURCE


OUTPUTS = (
    ("info_display.original.xml", (0x4993D72F, 0xA8B1EF6E)),
    ("stringtable_pc.original.sta", (0xDAE04616, 0x14284C8D)),
    ("items.original.xml", (0xE6CA5AB0, 0xC3CF45A3)),
    ("stringtable.original.sta", (0x8405B8E4, 0xC0554C7B)),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract(source: Path, outdir: Path) -> None:
    print("Проверка SHA-256 оригинального afterbirthp.a...", flush=True)
    digest = sha256(source)
    if digest != EXPECTED_SOURCE:
        if digest == EXPECTED_OUTPUT:
            raise SystemExit(
                "Этот afterbirthp.a уже пропатчен русским переводом.\n"
                "Сначала верните оригинальные файлы пунктом 3 меню translator.bat\n"
                "или используйте backups\\afterbirthp.a.original."
            )
        raise SystemExit(
            "Неподдерживаемый afterbirthp.a.\n"
            f"Ожидаемый SHA-256 оригинала: {EXPECTED_SOURCE}\n"
            f"Фактический SHA-256:         {digest}"
        )

    outdir.mkdir(parents=True, exist_ok=True)
    with Archive(str(source)) as archive:
        for relative, key in OUTPUTS:
            entry = archive.by_key.get(key)
            if entry is None:
                raise SystemExit(f"В архиве отсутствует нужная запись: {key}")
            ok, computed = archive.verify(entry)
            if not ok:
                raise SystemExit(
                    f"Не совпала контрольная сумма {relative}: "
                    f"0x{computed:08x} != 0x{entry.x:08x}"
                )
            data = archive.decode(entry)
            if len(data) != entry.size:
                raise SystemExit(f"Не совпал декодированный размер {relative}")
            destination = outdir / relative
            destination.write_bytes(data)
            print(f"{relative}: {len(data)} bytes, mount_checksum=0x{computed:08x}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="original afterbirthp.a")
    parser.add_argument(
        "outdir",
        type=Path,
        nargs="?",
        default=Path("original-sources"),
        help="output directory (default: original-sources)",
    )
    args = parser.parse_args()
    extract(args.source.resolve(), args.outdir.resolve())


if __name__ == "__main__":
    main()

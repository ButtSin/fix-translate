#!/usr/bin/env python3
"""Validate translation sources and executable-patch metadata."""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from archive import mount_checksum


ROOT = Path(__file__).resolve().parent.parent
INFO_PATH = ROOT / "translation" / "info_display.ru.xml"
STA_PATH = ROOT / "translation" / "stringtable_pc.ru.sta"
PATCH_PATH = ROOT / "patches" / "isaac-ng.ru.patch.json"
NAME_INDEX_PATH = ROOT / "translation" / "items-id-name.md"

EXPECTED_SECTIONS = {
    "collectibles": "collectible",
    "trinkets": "trinket",
    "pills": "pill",
    "cards": "card",
}
ALLOWED_INFO_ATTRIBUTES = {
    "text",
    "collectible",
    "notcollectible",
    "trinket",
    "nottrinket",
    "player",
    "notplayer",
    "tag",
}
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
HEX_BYTES_RE = re.compile(r"^(?:[0-9a-fA-F]{2})+$")


class ValidationError(Exception):
    """Raised when a translation source or patch violates the expected format."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def validate_info_display() -> tuple[dict[str, tuple[int, int]], dict[str, list[int]]]:
    """Validate info_display.ru.xml as a multi-section XML fragment."""

    raw = INFO_PATH.read_text(encoding="utf-8-sig")
    try:
        document = ET.fromstring("<root>" + raw + "</root>")
    except ET.ParseError as exc:
        raise ValidationError(f"{INFO_PATH.relative_to(ROOT)}: XML error: {exc}") from exc

    section_names = [element.tag for element in document]
    expected_order = list(EXPECTED_SECTIONS)
    require(
        section_names == expected_order,
        f"{INFO_PATH.relative_to(ROOT)}: expected sections {expected_order}, got {section_names}",
    )

    counts: dict[str, tuple[int, int]] = {}
    ids_by_section: dict[str, list[int]] = {}
    for section in document:
        item_tag = EXPECTED_SECTIONS[section.tag]
        seen_ids: set[str] = set()
        ids: list[int] = []
        object_count = 0
        info_count = 0

        for item in section:
            require(
                item.tag == item_tag,
                f"{INFO_PATH.relative_to(ROOT)}: <{section.tag}> contains <{item.tag}>, expected <{item_tag}>",
            )
            object_id = item.get("id", "")
            require(
                object_id.isdigit(),
                f"{INFO_PATH.relative_to(ROOT)}: <{item_tag}> has invalid id {object_id!r}",
            )
            require(
                object_id not in seen_ids,
                f"{INFO_PATH.relative_to(ROOT)}: duplicate id {object_id} in <{section.tag}>",
            )
            seen_ids.add(object_id)
            ids.append(int(object_id))
            object_count += 1

            infos = list(item)
            require(
                bool(infos),
                f"{INFO_PATH.relative_to(ROOT)}: <{item_tag} id={object_id}> has no <info> lines",
            )
            for info in infos:
                require(
                    info.tag == "info",
                    f"{INFO_PATH.relative_to(ROOT)}: <{item_tag} id={object_id}> contains <{info.tag}>",
                )
                attributes = set(info.attrib)
                unknown = attributes - ALLOWED_INFO_ATTRIBUTES
                require(
                    not unknown,
                    f"{INFO_PATH.relative_to(ROOT)}: unknown <info> attributes: {sorted(unknown)}",
                )
                require(
                    "text" in attributes,
                    f"{INFO_PATH.relative_to(ROOT)}: <info> without text near <{item_tag} id={object_id}>",
                )
                require(
                    len(list(info)) == 0,
                    f"{INFO_PATH.relative_to(ROOT)}: <info> must be self-closing",
                )
                info_count += 1

        counts[section.tag] = (object_count, info_count)
        ids_by_section[section.tag] = sorted(ids)

    return counts, ids_by_section


def validate_name_index(expected_ids: dict[str, list[int]]) -> int:
    """Validate that items-id-name.md lists the exact IDs from info_display."""

    if not NAME_INDEX_PATH.is_file():
        raise ValidationError(f"{NAME_INDEX_PATH.relative_to(ROOT)}: file is missing")

    markers = {
        "collectibles": "## Предметы (",
        "trinkets": "## Брелоки (",
        "pills": "## Пилюли (",
        "cards": "## Карты (",
    }
    found: dict[str, list[int]] = {section: [] for section in markers}
    current: str | None = None

    for line in NAME_INDEX_PATH.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("## "):
            current = None
            for section, marker in markers.items():
                if line.startswith(marker):
                    current = section
                    break
            continue
        if current is None:
            continue
        match = re.match(r"^\|\s*(\d+)\s*\|", line)
        if match:
            found[current].append(int(match.group(1)))

    for section, expected in expected_ids.items():
        require(
            sorted(found[section]) == sorted(expected),
            f"{NAME_INDEX_PATH.relative_to(ROOT)}: IDs for {section} do not match info_display",
        )
    return sum(len(ids) for ids in found.values())


def validate_stringtable() -> tuple[int, int, int]:
    """Validate stringtable_pc.ru.sta and its per-key language slots."""

    try:
        root = ET.parse(STA_PATH).getroot()
    except ET.ParseError as exc:
        raise ValidationError(f"{STA_PATH.relative_to(ROOT)}: XML error: {exc}") from exc

    require(root.tag == "stringtable", f"{STA_PATH.relative_to(ROOT)}: root must be <stringtable>")
    languages = root.find("languages")
    require(languages is not None, f"{STA_PATH.relative_to(ROOT)}: missing <languages>")

    language_nodes = languages.findall("language")
    by_name = {node.get("name"): node for node in language_nodes}
    require("Russian" in by_name, f"{STA_PATH.relative_to(ROOT)}: Russian language is missing")
    require(
        by_name["Russian"].get("index") == "5",
        f"{STA_PATH.relative_to(ROOT)}: Russian index must be 5, got {by_name['Russian'].get('index')!r}",
    )

    string_slots = [node for node in language_nodes if node.get("name") != "Key"]
    keys = list(root.iter("key"))
    require(bool(keys), f"{STA_PATH.relative_to(ROOT)}: no <key> blocks found")

    seen_names: set[str] = set()
    for key in keys:
        name = key.get("name", "")
        require(bool(name), f"{STA_PATH.relative_to(ROOT)}: <key> without a name")
        require(name not in seen_names, f"{STA_PATH.relative_to(ROOT)}: duplicate key {name}")
        seen_names.add(name)

        children = list(key)
        require(
            all(child.tag == "string" for child in children),
            f"{STA_PATH.relative_to(ROOT)}: key {name} contains a non-<string> child",
        )
        require(
            len(children) == len(string_slots),
            f"{STA_PATH.relative_to(ROOT)}: key {name} has {len(children)} strings, expected {len(string_slots)}",
        )

    russian_slot = int(by_name["Russian"].get("index", "-1"))
    return len(keys), len(string_slots), russian_slot


def validate_exe_patch() -> int:
    """Validate the JSON byte-edit specification for isaac-ng.exe."""

    try:
        spec = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"{PATCH_PATH.relative_to(ROOT)}: {exc}") from exc

    require(isinstance(spec, dict), f"{PATCH_PATH.relative_to(ROOT)}: root must be an object")
    require(
        spec.get("format") == "kage-exe-hex-edits-v1",
        f"{PATCH_PATH.relative_to(ROOT)}: unsupported format {spec.get('format')!r}",
    )
    for field in ("originalSha256", "patchedSha256"):
        value = spec.get(field)
        require(
            isinstance(value, str) and bool(SHA256_RE.fullmatch(value)),
            f"{PATCH_PATH.relative_to(ROOT)}: {field} must be a 64-character hex SHA-256",
        )

    edits = spec.get("edits")
    require(isinstance(edits, list) and bool(edits), f"{PATCH_PATH.relative_to(ROOT)}: edits must be non-empty")

    ranges: list[tuple[int, int, int]] = []
    for index, edit in enumerate(edits):
        require(
            isinstance(edit, list) and len(edit) == 2,
            f"{PATCH_PATH.relative_to(ROOT)}: edit {index} must be [offset, hex]",
        )
        offset, replacement = edit
        require(
            isinstance(offset, int) and not isinstance(offset, bool) and offset >= 0,
            f"{PATCH_PATH.relative_to(ROOT)}: edit {index} has invalid offset {offset!r}",
        )
        require(
            isinstance(replacement, str) and bool(HEX_BYTES_RE.fullmatch(replacement)),
            f"{PATCH_PATH.relative_to(ROOT)}: edit {index} has invalid replacement bytes",
        )
        ranges.append((offset, offset + len(replacement) // 2, index))

    ranges.sort()
    for previous, current in zip(ranges, ranges[1:]):
        require(
            current[0] >= previous[1],
            f"{PATCH_PATH.relative_to(ROOT)}: edits {previous[2]} and {current[2]} overlap",
        )

    block = bytes.fromhex(edits[-1][1])
    base_address = 0x00C1FB20
    expected_labels = [
        (0x00C1FB20, " Скорость"),
        (0x00C1FB90, " Скорострельность"),
        (0x00C1FB3E, " Урон"),
        (0x00C1FB48, " Дальность"),
        (0x00C1FB5C, " Скорость снаряда"),
        (0x00C1FB7E, " Удача"),
    ]
    expected_refs = []
    for address, label in expected_labels:
        encoded = label.encode("utf-8")
        position = address - base_address
        require(
            position >= 0 and block[position : position + len(encoded)] == encoded,
            f"{PATCH_PATH.relative_to(ROOT)}: label block mismatch for {label!r} at {address:#x}",
        )
        require(
            block[position + len(encoded) : position + len(encoded) + 1] == b"\0",
            f"{PATCH_PATH.relative_to(ROOT)}: label {label!r} is not NUL-terminated",
        )
        expected_refs.append((len(encoded), address))

    found_refs = []
    push_pattern = re.compile(rb"\x6a(.)\x68(....)", re.DOTALL)
    for edit in edits[:-1]:
        replacement = bytes.fromhex(edit[1])
        match = push_pattern.search(replacement)
        if match:
            found_refs.append(
                (match.group(1)[0], int.from_bytes(match.group(2), "little"))
            )

    require(
        found_refs == expected_refs * 2,
        f"{PATCH_PATH.relative_to(ROOT)}: executable label references do not match "
        "Speed, Tears, Damage, Range, Shot speed, Luck",
    )

    return len(edits)


def main() -> int:
    try:
        info_counts, info_ids = validate_info_display()
        name_index_count = validate_name_index(info_ids)
        key_count, slot_count, russian_index = validate_stringtable()
        edit_count = validate_exe_patch()
    except ValidationError as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 1

    print("Validation OK")
    for section, (objects, infos) in info_counts.items():
        print(f"  {section}: {objects} objects, {infos} <info> lines")
    print(f"  name index: {name_index_count} IDs match info_display")
    print(
        f"  stringtable: {key_count} keys, {slot_count} strings per key, "
        f"Russian language index {russian_index} (5th <string>)"
    )
    print(f"  exe patch: {edit_count} byte edits")
    print("Current translation checksums for README/manifest review:")
    for label, path in (
        ("info_display.ru.xml", INFO_PATH),
        ("stringtable_pc.ru.sta", STA_PATH),
    ):
        data = path.read_bytes()
        print(f"  {label}: size={len(data)}, mount_checksum=0x{mount_checksum(data):08x}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

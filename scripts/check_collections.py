"""Check curated collections against the current weekly catalog, without network access."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def required_text(record: dict, key: str, location: str) -> str:
    value = record.get(key) if isinstance(record, dict) else None
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{location}.{key} must be nonempty text without outer whitespace")
    return value


def check_copy(record: dict, location: str, zh: str = "zh", en: str = "en") -> None:
    if not re.search(r"[\u3400-\u9fff]", required_text(record, zh, location)):
        raise ValueError(f"{location}.{zh} needs Chinese copy")
    if not re.search(r"[a-zA-Z]", required_text(record, en, location)):
        raise ValueError(f"{location}.{en} needs English copy")


def check_collections(collections: list, names: set[str]) -> tuple[int, list[str]]:
    """Use the same lowercased full names as the app's repoByNameLower lookup."""
    if not isinstance(collections, list) or not collections:
        raise ValueError("Expected a nonempty array of collections")

    seen = {key: set() for key in ("id", "zh", "en", "name")}
    missing: list[str] = []
    for index, group in enumerate(collections):
        location = f"collections[{index}]"
        slug = required_text(group, "id", location)
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"{location} has an invalid id: {slug}")
        check_copy(group, slug)
        check_copy(group, slug, "descriptionZh", "descriptionEn")
        for key in ("id", "zh", "en"):
            value = group[key].lower()
            if value in seen[key]:
                raise ValueError(f"{slug} repeats collection {key}: {value}")
            seen[key].add(value)

        items = group.get("items")
        if not isinstance(items, list) or not 4 <= len(items) <= 6:
            raise ValueError(f"{slug} needs 4 to 6 curated items")
        found = 0
        for item_index, item in enumerate(items):
            location = f"{slug}.items[{item_index}]"
            name = required_text(item, "name", location)
            check_copy(item, location)
            key = name.lower()
            if key in seen["name"]:
                raise ValueError(f"{slug} repeats a project: {name}")
            seen["name"].add(key)
            if key in names:
                found += 1
            else:
                missing.append(f"{slug}: {name}")
        if found < 3:
            raise ValueError(f"{slug} has only {found} live items, expected at least 3. Missing: {missing}")
    return len(seen["name"]), missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="Fail on any missing project")
    args = parser.parse_args()
    try:
        collections = json.loads((ROOT / "src/data/collections.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / "public/data/repos.json").read_text(encoding="utf-8"))
        column = catalog["fields"].index("fullName")
        names = {row[column].lower() for row in catalog["rows"]}
        total, missing = check_collections(collections, names)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        print(f"Collection validation failed: {error}", file=sys.stderr)
        return 1

    for item in missing:
        print(f"Warning: project missing from current catalog: {item}", file=sys.stderr)
    print(f"{len(collections)} collections, {total - len(missing)}/{total} projects resolved")
    return int(args.strict and bool(missing))


if __name__ == "__main__":
    sys.exit(main())

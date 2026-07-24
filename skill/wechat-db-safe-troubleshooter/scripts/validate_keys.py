#!/usr/bin/env python3
"""Validate a WeChat key JSON file without printing key values."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
from pathlib import Path


HEX_KEY = re.compile(r"^[0-9a-fA-F]{64}$")


def safe_relative_db(value: str) -> Path | None:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or path.suffix != ".db":
        return None
    return path


def validate(keys_path: Path, db_storage: Path | None) -> tuple[dict[str, object], int]:
    try:
        with keys_path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        return {"readable": False, "error": type(exc).__name__, "usable_keys": 0}, 2

    if not isinstance(raw, dict):
        return {"readable": True, "json_object": False, "usable_keys": 0}, 2

    usable = 0
    invalid = 0
    existing = 0
    missing = 0
    metadata = 0
    for rel, key in raw.items():
        if isinstance(rel, str) and rel.startswith("__"):
            metadata += 1
            continue
        safe_path = safe_relative_db(rel) if isinstance(rel, str) else None
        if safe_path is None or not isinstance(key, str) or not HEX_KEY.fullmatch(key):
            invalid += 1
            continue
        usable += 1
        if db_storage is not None:
            if (db_storage / safe_path).is_file():
                existing += 1
            else:
                missing += 1

    mode = stat.S_IMODE(keys_path.stat().st_mode)
    report: dict[str, object] = {
        "readable": True,
        "json_object": True,
        "usable_keys": usable,
        "invalid_entries": invalid,
        "metadata_entries": metadata,
        "file_mode": f"{mode:04o}",
        "recommended_file_mode": "0600",
        "raw_keys_displayed": False,
    }
    if db_storage is not None:
        report["referenced_databases_found"] = existing
        report["referenced_databases_missing"] = missing
    return report, 0 if usable > 0 and missing == 0 else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keys", type=Path, required=True)
    parser.add_argument("--db-storage", type=Path)
    args = parser.parse_args()

    keys_path = args.keys.expanduser()
    db_storage = args.db_storage.expanduser() if args.db_storage else None
    report, code = validate(keys_path, db_storage)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    os.umask(0o077)
    raise SystemExit(main())

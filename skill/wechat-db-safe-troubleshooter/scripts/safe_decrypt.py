#!/usr/bin/env python3
"""Snapshot first, then optionally decrypt copied macOS WeChat databases."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path


DEFAULT_BASE = Path.home() / "Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files"
DEFAULT_WORK_ROOT = Path("/tmp/wechat-db-safe-analysis")
HEX_KEY = re.compile(r"^[0-9a-fA-F]{64}$")
RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
PAGE_SIZE = 4096


def find_db_storage(base: Path) -> Path:
    candidates = sorted(path for path in base.glob("*/db_storage") if path.is_dir())
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        raise SystemExit("Multiple db_storage directories found; pass --db-storage explicitly.")
    if base.name == "db_storage" and base.is_dir():
        return base
    raise SystemExit("Could not find db_storage.")


def safe_relative_db(value: str) -> Path | None:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or path.suffix != ".db":
        return None
    return path


def load_keys(keys_path: Path) -> dict[Path, str]:
    with keys_path.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict):
        raise SystemExit("Keys JSON must be an object.")
    keys: dict[Path, str] = {}
    for rel, key in raw.items():
        if isinstance(rel, str) and rel.startswith("__"):
            continue
        safe_path = safe_relative_db(rel) if isinstance(rel, str) else None
        if safe_path is None or not isinstance(key, str) or not HEX_KEY.fullmatch(key):
            continue
        keys[safe_path] = key
    if not keys:
        raise SystemExit("No usable database keys found.")
    return keys


def sidecars(path: Path) -> tuple[Path, ...]:
    return (
        path,
        Path(str(path) + "-wal"),
        Path(str(path) + "-shm"),
        path.with_suffix(path.suffix + ".material"),
    )


def inventory(db_storage: Path, keyed_paths: set[Path] | None) -> list[Path]:
    selected: set[Path] = set()
    if keyed_paths:
        for rel in keyed_paths:
            for candidate in sidecars(db_storage / rel):
                if candidate.is_file():
                    selected.add(candidate)
    else:
        for candidate in db_storage.rglob("*"):
            if not candidate.is_file():
                continue
            if (
                candidate.name.endswith(".db")
                or candidate.name.endswith("-wal")
                or candidate.name.endswith("-shm")
                or candidate.name.endswith(".material")
            ):
                selected.add(candidate)
    return sorted(selected)


def prepare_run_dir(work_root: Path, run_id: str, dry_run: bool) -> Path:
    if not RUN_ID.fullmatch(run_id):
        raise SystemExit("Unsafe run ID.")
    work_root = work_root.expanduser().resolve()
    run_dir = work_root / run_id
    if run_dir.exists():
        raise SystemExit("Run directory already exists; use a unique run ID.")
    if not dry_run:
        run_dir.mkdir(parents=True, mode=0o700)
        os.chmod(run_dir, 0o700)
    return run_dir


def is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def copy_snapshot(db_storage: Path, snapshot_dir: Path, files: list[Path], dry_run: bool) -> None:
    for source in files:
        relative = source.relative_to(db_storage)
        destination = snapshot_dir / relative
        if dry_run:
            print(f"[dry-run] copy {relative}")
            continue
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        shutil.copy2(source, destination)
        os.chmod(destination, 0o600)


def find_sqlcipher() -> str:
    candidates = (
        Path("/opt/homebrew/opt/sqlcipher/bin/sqlcipher"),
        Path("/usr/local/bin/sqlcipher"),
    )
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    from_path = shutil.which("sqlcipher")
    if from_path:
        return from_path
    raise SystemExit("sqlcipher not found; install it before decryption.")


def sqlite_quote(path: Path) -> str:
    return str(path).replace("'", "''")


def verify_sqlite(path: Path) -> None:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
        result = connection.execute("PRAGMA quick_check").fetchone()
        if not result or result[0] != "ok":
            raise RuntimeError("SQLite quick_check failed")
    finally:
        connection.close()


def decrypt_one(binary: str, source: Path, destination: Path, key: str) -> bool:
    temporary = destination.with_name(destination.name + ".tmp")
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    commands = f"""PRAGMA key = "x'{key}'";
PRAGMA cipher_page_size = {PAGE_SIZE};
ATTACH DATABASE '{sqlite_quote(temporary)}' AS plaintext KEY '';
SELECT sqlcipher_export('plaintext');
DETACH DATABASE plaintext;
"""
    try:
        result = subprocess.run(
            [binary, str(source)],
            input=commands,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0 or "Error" in result.stderr:
            raise RuntimeError("sqlcipher failed")
        if not temporary.is_file() or temporary.stat().st_size == 0:
            raise RuntimeError("empty plaintext output")
        verify_sqlite(temporary)
        os.chmod(temporary, 0o600)
        os.replace(temporary, destination)
        return True
    except Exception as exc:
        if temporary.exists():
            temporary.unlink()
        print(f"[fail] {source.name}: {type(exc).__name__}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keys", type=Path)
    parser.add_argument("--db-storage", type=Path)
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--run-id")
    parser.add_argument("--snapshot-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    db_storage = (
        args.db_storage.expanduser().resolve()
        if args.db_storage
        else find_db_storage(args.base.expanduser()).resolve()
    )
    if not db_storage.is_dir():
        raise SystemExit("db_storage does not exist.")
    resolved_work_root = args.work_root.expanduser().resolve()
    if "xwechat_files" in resolved_work_root.parts or is_within(resolved_work_root, db_storage):
        raise SystemExit("Refusing to write work files inside the WeChat data tree.")

    keys = load_keys(args.keys.expanduser()) if args.keys else {}
    if not keys and not args.snapshot_only:
        raise SystemExit("Pass --keys for decryption or --snapshot-only for copying.")

    run_id = args.run_id or f"wechat-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    run_dir = prepare_run_dir(resolved_work_root, run_id, args.dry_run)
    snapshot_dir = run_dir / "snapshot"
    decrypted_dir = run_dir / "decrypted"
    files = inventory(db_storage, set(keys) if keys else None)
    if not files:
        raise SystemExit("No database or sidecar files found.")

    if not args.dry_run:
        snapshot_dir.mkdir(mode=0o700)
    copy_snapshot(db_storage, snapshot_dir, files, args.dry_run)
    print(f"run_id={run_id}")
    print(f"snapshot_files={len(files)}")

    if args.snapshot_only:
        print("original_modified=false")
        return 0

    if args.dry_run:
        print(f"planned_decryptions={len(keys)}")
        print("raw_keys_displayed=false")
        return 0

    binary = find_sqlcipher()
    decrypted = 0
    failed = 0
    for relative, key in sorted(keys.items()):
        source = snapshot_dir / relative
        if not source.is_file():
            failed += 1
            print(f"[fail] missing snapshot database: {relative}", file=sys.stderr)
            continue
        destination = decrypted_dir / relative
        if decrypt_one(binary, source, destination, key):
            decrypted += 1
        else:
            failed += 1
    print(f"decrypted={decrypted}")
    print(f"failed={failed}")
    print("original_modified=false")
    print(f"decrypted_root={decrypted_dir}")
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    os.umask(0o077)
    raise SystemExit(main())

#!/usr/bin/env python3
"""Read-only macOS WeChat environment inspection.

This script never launches WeChat, opens a database, or changes SIP.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import plistlib
import shutil
import subprocess
from pathlib import Path


DEFAULT_APP = Path("/Applications/WeChat.app")
DEFAULT_BASE = Path.home() / "Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files"


def run_text(command: list[str]) -> str | None:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    output = (result.stdout or result.stderr).strip()
    return output or None


def inspect_app(app: Path) -> dict[str, object]:
    info_path = app / "Contents/Info.plist"
    result: dict[str, object] = {
        "exists": app.is_dir(),
        "info_plist_exists": info_path.is_file(),
        "short_version": None,
        "bundle_version": None,
        "architectures": [],
    }
    if not info_path.is_file():
        return result

    with info_path.open("rb") as handle:
        info = plistlib.load(handle)
    result["short_version"] = info.get("CFBundleShortVersionString")
    result["bundle_version"] = info.get("CFBundleVersion")

    executable_name = info.get("CFBundleExecutable")
    executable = app / "Contents/MacOS" / executable_name if executable_name else None
    if executable and executable.is_file():
        arch_text = run_text(["lipo", "-archs", str(executable)])
        if arch_text:
            result["architectures"] = arch_text.split()
        else:
            file_text = run_text(["file", str(executable)])
            if file_text:
                result["architecture_description"] = file_text.split(":", 1)[-1].strip()
    return result


def inspect_databases(base: Path, show_paths: bool) -> dict[str, object]:
    candidates = sorted(path for path in base.glob("*/db_storage") if path.is_dir())
    counts = []
    for candidate in candidates:
        counts.append(
            {
                "database_files": sum(1 for path in candidate.rglob("*.db") if path.is_file()),
                "sidecar_files": sum(
                    1
                    for path in candidate.rglob("*")
                    if path.is_file()
                    and (
                        path.name.endswith("-wal")
                        or path.name.endswith("-shm")
                        or path.name.endswith(".material")
                    )
                ),
                **({"path": str(candidate)} if show_paths else {}),
            }
        )
    return {
        "base_exists": base.is_dir(),
        "db_storage_count": len(candidates),
        "candidates": counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=DEFAULT_APP, help="WeChat.app to inspect without launching")
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE, help="xwechat_files base directory")
    parser.add_argument("--show-paths", action="store_true", help="Include local database paths")
    args = parser.parse_args()

    app = args.app.expanduser()
    base = args.base.expanduser()
    csrutil = run_text(["csrutil", "status"])
    report = {
        "host_architecture": platform.machine(),
        "wechat_app": inspect_app(app),
        "database_inventory": inspect_databases(base, args.show_paths),
        "sqlcipher_available": bool(
            shutil.which("sqlcipher")
            or Path("/opt/homebrew/opt/sqlcipher/bin/sqlcipher").is_file()
            or Path("/usr/local/bin/sqlcipher").is_file()
        ),
        "sip_status": csrutil,
        "read_only": True,
        "launched_wechat": False,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    raise SystemExit(main())

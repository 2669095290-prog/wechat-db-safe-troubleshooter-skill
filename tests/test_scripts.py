from __future__ import annotations

import json
import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skill/wechat-db-safe-troubleshooter/scripts"


class ScriptTests(unittest.TestCase):
    def run_script(self, name: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / name), *arguments],
            capture_output=True,
            text=True,
            timeout=20,
        )

    def test_environment_inspection_does_not_launch_app(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / "WeChat.app"
            contents = app / "Contents"
            contents.mkdir(parents=True)
            with (contents / "Info.plist").open("wb") as handle:
                plistlib.dump(
                    {
                        "CFBundleShortVersionString": "4.1.12",
                        "CFBundleVersion": "269338",
                        "CFBundleExecutable": "WeChat",
                    },
                    handle,
                )
            base = root / "xwechat_files"
            storage = base / "wxid_example/db_storage/message"
            storage.mkdir(parents=True)
            (storage / "message_0.db").write_bytes(b"encrypted")

            result = self.run_script(
                "inspect_environment.py",
                "--app",
                str(app),
                "--base",
                str(base),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["wechat_app"]["short_version"], "4.1.12")
            self.assertEqual(report["database_inventory"]["db_storage_count"], 1)
            self.assertFalse(report["launched_wechat"])

    def test_key_validation_never_prints_values(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            storage = root / "db_storage"
            (storage / "message").mkdir(parents=True)
            (storage / "message/message_0.db").write_bytes(b"encrypted")
            keys = root / "wechat_keys.json"
            fake_key = "a" * 64
            keys.write_text(json.dumps({"message/message_0.db": fake_key}), encoding="utf-8")

            result = self.run_script(
                "validate_keys.py",
                "--keys",
                str(keys),
                "--db-storage",
                str(storage),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(fake_key, result.stdout)
            report = json.loads(result.stdout)
            self.assertEqual(report["usable_keys"], 1)
            self.assertFalse(report["raw_keys_displayed"])

    def test_snapshot_copy_preserves_original(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            storage = root / "db_storage"
            (storage / "message").mkdir(parents=True)
            source = storage / "message/message_0.db"
            sidecar = storage / "message/message_0.db-wal"
            source.write_bytes(b"encrypted-db")
            sidecar.write_bytes(b"encrypted-wal")
            work = root / "work"

            result = self.run_script(
                "safe_decrypt.py",
                "--db-storage",
                str(storage),
                "--work-root",
                str(work),
                "--run-id",
                "test-snapshot",
                "--snapshot-only",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(source.read_bytes(), b"encrypted-db")
            self.assertEqual(sidecar.read_bytes(), b"encrypted-wal")
            self.assertEqual(
                (work / "test-snapshot/snapshot/message/message_0.db").read_bytes(),
                b"encrypted-db",
            )

    def test_decrypt_dry_run_does_not_print_key(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            storage = root / "db_storage"
            (storage / "message").mkdir(parents=True)
            (storage / "message/message_0.db").write_bytes(b"encrypted")
            keys = root / "keys.json"
            fake_key = "b" * 64
            keys.write_text(json.dumps({"message/message_0.db": fake_key}), encoding="utf-8")

            result = self.run_script(
                "safe_decrypt.py",
                "--db-storage",
                str(storage),
                "--keys",
                str(keys),
                "--work-root",
                str(root / "work"),
                "--run-id",
                "test-dry-run",
                "--dry-run",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(fake_key, result.stdout)
            self.assertIn("planned_decryptions=1", result.stdout)

    def test_refuses_output_inside_wechat_data_tree(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            base = root / "xwechat_files"
            storage = base / "wxid_example/db_storage"
            storage.mkdir(parents=True)
            (storage / "message.db").write_bytes(b"encrypted")

            result = self.run_script(
                "safe_decrypt.py",
                "--db-storage",
                str(storage),
                "--work-root",
                str(base / "unsafe-output"),
                "--run-id",
                "unsafe-test",
                "--snapshot-only",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Refusing to write", result.stderr)


if __name__ == "__main__":
    unittest.main()

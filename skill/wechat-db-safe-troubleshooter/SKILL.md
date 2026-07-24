---
name: wechat-db-safe-troubleshooter
description: Safely install, transfer, inspect, snapshot, validate, decrypt, and troubleshoot local macOS WeChat 4.x SQLCipher database workflows. Use when Codex needs to diagnose Skill installation or model-selection failures, inspect a downloaded WeChat.app without launching it, inventory db_storage, validate an existing wechat_keys.json without exposing keys, create a snapshot-first dry run, decrypt only copied databases, assess version compatibility, or stop and recover safely after LLDB/SIP attempts.
---

# WeChat DB Safe Troubleshooter

Keep original WeChat databases untouched. Prefer diagnosis and reversible checks before decryption. Never treat a file named `wechat_keys.json` as valid until its structure is validated.

## Required reading

- Read `references/safety.md` before any snapshot, key validation, decryption, LLDB discussion, SIP discussion, cleanup, or version change.
- Read `references/troubleshooting.md` for installation, Codex model, permission, database discovery, key-file, and temporary-directory failures.
- Read `references/compatibility.md` before recommending any WeChat upgrade, downgrade, alternate build, or external key extractor.

## Workflow

1. Establish ownership and scope.
   - Confirm the Mac and WeChat account belong to the user or that the owner has explicitly authorized the work.
   - Confirm whether the goal is installation, inventory, snapshot, decryption, or message analysis.
2. Run read-only inspection.

```bash
python3 scripts/inspect_environment.py
```

   Use `--app /path/to/WeChat.app` to inspect a downloaded app without installing or launching it. Do not display local account paths unless the user explicitly requests them.
3. For inventory only, run a dry snapshot plan:

```bash
python3 scripts/safe_decrypt.py --snapshot-only --dry-run
```

4. For a real encrypted snapshot, use a unique run ID:

```bash
python3 scripts/safe_decrypt.py \
  --snapshot-only \
  --run-id "wechat-YYYYMMDD-HHMMSS"
```

5. If an already-authorized key file exists, validate its shape without printing values:

```bash
python3 scripts/validate_keys.py \
  --keys /path/to/wechat_keys.json \
  --db-storage /path/to/db_storage
```

6. Only when validation reports usable keys, perform a dry-run decryption plan:

```bash
python3 scripts/safe_decrypt.py \
  --keys /path/to/wechat_keys.json \
  --run-id "wechat-YYYYMMDD-HHMMSS" \
  --dry-run
```

7. For actual decryption, require `sqlcipher`, remove `--dry-run`, and decrypt only the newly created snapshot. Query decrypted SQLite files with read-only URIs.
8. Report the run ID, snapshot count, decrypted count, failed count, temporary output location, data-completeness limits, and redaction policy.

## Hard stops

- Do not open, query, decrypt, overwrite, or modify the original `db_storage`.
- Do not print, quote, log, commit, upload, or paste raw key values.
- Do not use another person's keys or database.
- Do not automatically run LLDB, `find_key*.py`, memory scanners, or MCP auto-sync servers.
- Do not disable SIP, change signing, alter WeChat login state, install an unverified app build, or downgrade WeChat automatically.
- If keys are absent or invalid, stop decryption. Explain that a separately authorized extraction process is required.
- If two authorized external extraction approaches both return `0/N`, stop repeated scanning and treat the tool/build combination as incompatible.
- If SIP was disabled for an authorized attempt, make restoration and verification the next task.

## Resources

- `scripts/inspect_environment.py`: read-only app, architecture, dependency, SIP-status, and database inventory.
- `scripts/validate_keys.py`: structural validation without revealing key values.
- `scripts/safe_decrypt.py`: snapshot-first dry run, copy, and optional SQLCipher decryption.
- `references/safety.md`: authorization, data handling, LLDB/SIP limits, cleanup, and reporting rules.
- `references/troubleshooting.md`: known failure patterns and recovery steps.
- `references/compatibility.md`: version/build interpretation and stop conditions.

# Safety policy

## Ownership and consent

- Work only on a Mac and WeChat account owned by the user or explicitly authorized by the owner.
- Treat chat databases, decrypted output, and database keys as sensitive personal data.
- Keep operations local. Do not transmit raw chat records, databases, or keys to external services.

## Risk tiers

### Tier 0: read-only diagnosis

Allowed without changing system state:

- Inspect `Info.plist`, app architecture, installed dependencies, SIP status, and database-file counts.
- Check whether a Skill file exists.
- Validate JSON structure without printing key values.

### Tier 1: safe snapshot

- Copy `.db`, `-wal`, `-shm`, and `.material` files into a unique directory under `/tmp/wechat-db-safe-analysis`.
- Never write into the original WeChat container.
- Remember that `/tmp` may be cleared after restart.

### Tier 2: snapshot decryption

- Require an already-authorized key mapping.
- Run `scripts/safe_decrypt.py`.
- Decrypt only copied snapshot files.
- Verify each plaintext output as SQLite before accepting it.
- Query plaintext databases in read-only mode.

### Tier 3: process attachment or system-security changes

LLDB attachment, process-memory scanning, SIP changes, code-signing changes, and WeChat login manipulation are high risk. This Skill does not bundle or automatically run those operations.

Before even discussing a Tier 3 action:

1. Warn that WeChat may freeze, exit, or expose sensitive keys.
2. Obtain explicit authorization from the device and account owner.
3. State the exact tool and scope.
4. Define a timeout and detach/stop condition.
5. Never display raw keys.
6. Restore SIP immediately after the attempt and verify `csrutil status`.

## Output handling

- Use permissions `0700` for sensitive directories and `0600` for key or plaintext files.
- Redact usernames in absolute paths, phone numbers, verification codes, passwords, tokens, and external links from user-facing reports.
- Do not commit test databases, real snapshots, key files, decrypted output, or chat exports.
- If a screenshot may contain a key, ask the user to obscure long hexadecimal strings before sharing it.

## Cleanup

- Delete only the unique temporary run directory created by this workflow.
- Never use a broad deletion command against `~/Library/Containers`, `xwechat_files`, or `db_storage`.
- Do not silently delete a snapshot the user asked to retain.

## Reporting

State:

- what was inspected or copied;
- whether original data remained unchanged;
- the run ID and temporary output location, with usernames redacted;
- counts of planned, copied, decrypted, and failed files;
- whether results are incomplete;
- whether SIP is enabled after any authorized high-risk attempt.

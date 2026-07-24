# Troubleshooting

## Skill installed but not invoked

1. Confirm `~/.codex/skills/<skill-name>/SKILL.md` exists.
2. Restart Codex after installation.
3. Create a new task and invoke the Skill explicitly with `$wechat-db-safe-troubleshooter`.
4. If Codex reports an unsupported model, switch the task to Auto/Recommended or a model supported by the account. A failed task may retain its old model, so create a new task.

Model-selection failures happen before a Skill runs and do not prove the Skill package is broken.

## Database not found

- Confirm WeChat has been installed and the owner is logged in.
- The usual base is:

```text
~/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files
```

- Grant Full Disk Access to the local terminal or Codex only when macOS reports a permission denial.
- If multiple `db_storage` directories exist, require an explicit path. Do not guess.

## Dry-run succeeds

A successful dry run proves:

- the Skill can run;
- the database directory can be inventoried;
- the planned sidecar set can be identified.

It does not prove:

- that a snapshot has been copied;
- that keys exist or match;
- that SQLCipher decryption will succeed.

## Snapshot succeeds

Report the unique snapshot directory and copied-file count. Do not call sidecars separate databases. Keep the original directory untouched.

## Key file exists but has no usable keys

A filename alone is not evidence. Validate that:

- the JSON root is an object;
- non-metadata keys are safe relative database paths;
- values are exactly 64 hexadecimal characters;
- referenced database files exist in the selected `db_storage`.

Do not reveal values. Do not reuse keys from another Mac or account.

## External extractor reports 0/N

Possible causes include:

- relevant databases were not loaded in the current WeChat process;
- the WeChat build changed the in-memory representation;
- the extractor's pattern or page-verification logic is incompatible;
- the app is running under an unexpected architecture.

After two explicitly authorized approaches both return `0/N`, stop repeated scanning. Do not recommend random patches, repeated SIP changes, or a downgrade against live user data.

## Temporary files

`/tmp` and `/private/tmp` refer to the same temporary area on macOS. Files there may disappear after restart or system cleanup.

## Restore SIP

On Apple silicon:

1. Shut down the Mac.
2. Hold the power button until startup options appear.
3. Choose **Options**, then **Continue**.
4. Open **Utilities > Terminal**.
5. Run `csrutil enable`.
6. Restart and verify `csrutil status` reports enabled.

Do not keep SIP disabled merely because a key-extraction attempt failed.

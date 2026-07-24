# Compatibility guidance

## Capture exact identity

Do not reason from a shortened version label alone. Record:

- `CFBundleShortVersionString`;
- `CFBundleVersion`;
- executable architectures;
- the architecture used by the running process.

Use `scripts/inspect_environment.py --app /path/to/WeChat.app` to inspect an app without installing or launching it.

## Known evidence

An archived third-party extractor previously advertised testing on macOS arm64 WeChat `4.1.2.241`. Treat that as evidence for one exact build, not a guarantee for every `4.x` release.

- `4.1.2.241` and `4.1.12` are different versions.
- WeChat `4.1.11` and `4.1.12` must be treated as unverified for that old extractor.
- A Universal binary can contain both `x86_64` and `arm64`; still confirm the running process architecture.

## Upgrade and downgrade rules

- Do not install a downloaded build over the current WeChat merely to make an extractor work.
- Do not downgrade an existing profile from a newer WeChat to an older build without a complete backup and an isolated test environment.
- An older app may fail to open newer databases or may change local state.
- A newer app may migrate database formats and reduce compatibility with old tools.

## Decision rule

If a downloaded version is not the exact tested build, do not describe it as supported. If two authorized extraction strategies return zero verified keys, declare the extractor/build combination incompatible and restore normal system security.

# Contributing to VP2-CarPlay

Start with a small, reproducible observation. English is preferred for public issues and pull requests. Polish is welcome. Keep the scope to the Continental VP2 running **13.00.80.01** in the 2017 Citroën Jumper.

## Report evidence

1. Give the commit, host OS, tool versions, exact commands and expected result.
2. Label each observation as a hypothesis, static analysis, host test, emulation or authorized hardware test. Include the actual result and any failures. An exported name alone cannot establish a working device feature.
3. Share a minimal synthetic input or sanitized text summary. Remove VINs, serial numbers, addresses, phone identifiers, account names, tokens and location data. Avoid raw logs, USB captures and screenshots of private sessions.
4. For a possible security issue, use private reporting if enabled. Otherwise ask for a private channel without posting technical details or secrets.

## Submit a change

- Open an issue first for new dependencies, platform assumptions or hardware work. Prefer small changes with one purpose. Preserve the factory UI's priority.
- Use the [host instructions](docs/diagnostic.md). A firmware-free starting point is `python tools/p02.py --host`. Describe what you ran and what you could not verify.
- Update the relevant research notes and project logs. Explain ownership, lifetime and cancellation for new device interfaces.
- Stage explicit paths. Review `git diff --cached --name-status`, `git diff --cached --check` and the complete `git diff --cached` before submission. Inspect new files even when ignored locally.
- Submit only material you have the right to contribute. Identify authorship and list the origin, exact revision, license, exceptions and notice requirements for any proposed reuse. Discuss licensing before importing code. This repository has no project-wide license yet. The maintainers have not selected terms for general redistribution.

## Keep these out of the repository and issue tracker

Firmware and extracted content, SDKs, manufacturer DLLs, third-party executables, DSP images, proprietary headers, keys, certificates, identities, pairing data, confidential specifications and unlicensed assets. Keep authorized inputs under the ignored `firmware/`, `local/` and `upstream/` directories. Never attach a private archive to reproduce a bug.

No authentication bypasses, security policy changes, persistent installers, registry writes, bootloader changes or firmware modifications. Do not test on a vehicle without explicit owner authorization and a reviewed start, exit and recovery procedure. See [P02B bench limits](docs/P02B-bench.md) and [component notices](NOTICE-P02B.md).

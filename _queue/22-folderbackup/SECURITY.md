# Security Policy

## Supported versions

The latest release on the `main` branch is supported. This is a small tool and
older versions do not get backported fixes.

## Reporting a vulnerability

Please **do not** open a public issue for a security problem.

1. Open a private report through GitHub: the **Security** tab of
   [daily-tools](https://github.com/ItsMeAbhishekRai/daily-tools) ->
   **Report a vulnerability**
2. Include the version, the command you ran, and what an attacker could do with it

You can expect an answer within a few days. Once a fix is out, you are credited
in [CHANGELOG.md](CHANGELOG.md) unless you prefer otherwise.

## What this tool does with your data

- It reads the folder you name and writes one zip where you say; nothing else is touched
- Archive member names are built from paths relative to the folder, and any path that escapes it (`..`, a leading `/`, a drive letter) is refused
- Symlinks are never followed, so a link cannot pull `/etc` into the archive
- FIFOs, sockets and devices are skipped, so a stray pipe cannot hang the tool
- `verify` reports unsafe member names, so an archive from elsewhere can be checked before anyone extracts it
- Byte and file-count limits bound the work, and files are read in 1 MiB chunks so a large file cannot exhaust memory

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

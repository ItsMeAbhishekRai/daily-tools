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

- Archive member names are always relative to the folder you named: no absolute paths, no `..`, so an archive this tool writes cannot escape on extraction
- Symlinks are not followed unless you pass `--follow-symlinks`, and never when the link resolves outside the folder
- `--list` never decompresses: it reads the archive index only, so a hostile archive cannot expand in memory; `--verify` refuses an archive that declares more than `--max-bytes` or more than 200000 members
- An existing archive is not overwritten without `--force`

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

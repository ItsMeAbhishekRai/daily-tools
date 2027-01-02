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

- It only opens files for reading - the sshd_config you name, the socket listing, and the directory you ask it to walk - and it never writes, deletes or changes permissions.
- It never runs a command: no shell, no subprocess, no eval.
- It makes no network call and reads no credentials, key material or password hashes; it looks at file names and permission bits, never at the contents of a scanned file.
- Every read is bounded: at most 256 KiB per configuration file, at most 32 included files, and a directory walk capped by --max-entries and --max-depth.
- Symlinks are never followed during the walk, so a link planted in a scanned directory cannot pull the check outside it.
- Output contains file paths and permission problems only - no file contents, so a report is safe to paste into a ticket.

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

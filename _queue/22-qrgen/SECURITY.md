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

- Encodes only the text you give it. It makes no network calls and contacts
  nothing.
- Writes exactly one file: the path given to `--output`. It creates no other
  file, no temporary file and no cache.
- Reads at most 64 KiB from `--file` or stdin, and refuses to build an image
  larger than 4096x4096 pixels.
- No credentials are read or needed. Text you encode is not logged anywhere.

## Scope

In scope: anything that lets this tool read, change or send data it should not,
and any input that makes it crash, hang or consume unbounded memory or disk.
Out of scope: problems that need an already-compromised machine, and the fact
that a QR code you generate can be read by anyone who sees it - that is what a
QR code is.

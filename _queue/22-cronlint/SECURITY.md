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

- The tool never executes a command it reads - it parses text and prints a report
- It never writes to a crontab or to any other file; output goes to stdout only
- Input is capped at 1 MiB and must be a regular file, so a fifo or a device cannot hang it
- No network access, no telemetry, no credentials

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

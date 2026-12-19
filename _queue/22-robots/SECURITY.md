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

- No network access: the tool never fetches a robots.txt, so there is no SSRF and no DNS lookup.
- Reads only the file or stdin you name, refuses directories and anything over 2 MiB, and writes nothing.
- Matching is a hand-written wildcard matcher, not a regular expression, so a rule cannot inject a regex or trigger catastrophic backtracking; wildcard runs are collapsed and the path is capped at 4,096 characters.
- No `eval`, no `exec`, no shell, no subprocess, no temporary files.

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

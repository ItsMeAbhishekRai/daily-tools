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

- Reads only the URL or file you name, and writes nothing
- Fetches headers only: the response body is never read
- Follows redirects to http and https only, bounded by `--max-redirects`
- Refuses a URL with credentials in it, so nothing secret ends up in a log or a report
- Prints cookie names and flags, never cookie values
- Reads at most 256 KB of input, and stops at the first blank line that is not a new status line
- Starts no subprocess, runs no shell and evaluates no input
- The only network calls are the ones you ask for with a URL argument

## What this tool prints

Header values come from a server you do not control, so nothing is printed raw:
control characters are removed and each value is capped at 200 characters. Cookie
values are never printed at all - only the cookie's name and its flags.

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

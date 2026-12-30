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

- Reads only the file you name, or stdin; it opens nothing else and writes nothing
- Makes no network calls, reads no credentials and starts no subprocess
- Every regex quantifier is bounded and a line is cut at 4096 characters before masking, so a hostile line cannot make the masks backtrack over it
- The read is bounded by `--max-lines`, so a huge file cannot exhaust memory
- Invalid UTF-8 is replaced, not raised: a binary file is reported, not crashed on

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

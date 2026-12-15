# Security policy

## Reporting a vulnerability

Please report privately, not in a public issue:

- Open a [private security advisory](https://github.com/ItsMeAbhishekRai/daily-tools/security/advisories/new), or
- email **bluehackergroup@gmail.com** with `daily-tools security` in the subject.

Include what you ran, what happened, and what you expected. A proof of concept is
welcome but not required.

## What to expect

- Acknowledgement within 7 days.
- An assessment and a fix plan within 30 days for anything rated High or above.
- Credit in the CHANGELOG when a fix ships, unless you ask otherwise.

## Scope

In scope: the tools in `tools/`, the candidates in `_queue/`, the pipeline in
`_scripts/`, and the workflows in `.github/workflows/`.

Out of scope: vulnerabilities in GitHub itself, in Python, or in a service a tool
merely talks to.

## What this project already does

- Tools run only on the files, URLs and inputs you give them.
- The demo renderer executes `meta.json` as argv arrays with an executable
  allowlist. It does not use a shell.
- The publisher validates a candidate before it moves it, and the build runs in a
  throwaway copy inside a read-only job.
- No tool ships a credential, and no tool requires an API key.

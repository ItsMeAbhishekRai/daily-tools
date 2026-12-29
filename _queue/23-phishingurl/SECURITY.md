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

- Reads only the URLs you pass, the file you name with --from-file, or stdin; it opens nothing else and writes nothing
- Makes no network calls: no DNS lookup and no HTTP request, so the site you are checking never learns it was checked
- Control characters in a URL are escaped before printing, so a hostile link cannot rewrite your terminal
- Reads at most 1 MiB of input and scores at most 5000 URLs per run, so a huge list cannot exhaust memory
- No eval, no exec, no subprocess and no credentials: the tool reads no API key and no config file

## Scope

In scope: anything that lets this tool read, change or send data it should not.
Out of scope: problems that need an already-compromised machine, and issues in
third-party services the tool talks to.

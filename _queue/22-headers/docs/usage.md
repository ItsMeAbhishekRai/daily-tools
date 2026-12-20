# headers - usage

Audit the HTTP security headers a site sends, score them, and see every point lost.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py https://example.com`

fetch the headers of a URL and score them

### `python src/main.py saved-headers.txt`

audit a header block saved with curl -sSI

### `cat saved-headers.txt | python src/main.py`

read the header block from stdin

### `python src/main.py https://example.com --json`

machine-readable report

### `python src/main.py https://example.com --fail-under 90`

exit 1 below 90, for CI

### `python src/main.py https://example.com --timeout 5 --max-redirects 3`

tighten the network bounds


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The score is the weighted fraction of eleven rules that passed: a failed rule earns nothing, a warning earns 60% of its weight.
- HSTS is not scored for a plain-`http://` response, and the cookie rule is not scored when there is no `Set-Cookie`: both are removed from the denominator.
- `--fail-under` defaults to 80, which is grade B. Use 90 in CI if you want to hold the line at A.
- A saved header block can hold a redirect chain: blocks are separated by a blank line, and the last one is audited.

## What it checks

| Rule | Weight | Fails when |
| --- | --- | --- |
| `content-security-policy` | 20 | the header is missing, or only the Report-Only form is sent |
| `strict-transport-security` | 15 | missing, no `max-age`, or `max-age=0` (skipped for `http://`) |
| `frame-ancestors` | 10 | no `frame-ancestors` and no `X-Frame-Options` |
| `cookies` | 10 | a cookie has no `Secure`, or `SameSite=None` without it |
| `x-content-type-options` | 8 | missing, or not exactly `nosniff` |
| `referrer-policy` | 8 | missing, or `unsafe-url` |
| `permissions-policy` | 6 | missing, or a powerful feature is allowed for `*` |
| `cross-origin-opener-policy` | 6 | missing, or `unsafe-none` |
| `information-disclosure` | 6 | `Server` carries a version, or `X-Powered-By` is set |
| `cross-origin-resource-policy` | 5 | missing |
| `x-xss-protection` | 4 | the legacy filter is switched back on |

A rule that fails earns nothing; a rule with a warning earns 60% of its weight; a
rule that passes earns all of it. The score is `100 * earned / applicable`.

| Grade | Score |
| --- | --- |
| A | 90 and above |
| B | 80 to 89 |
| C | 70 to 79 |
| D | 60 to 69 |
| F | below 60 |

## Reading a saved header block

```bash
curl -sSI https://example.com > headers.txt
python src/main.py headers.txt
```

`curl -sSI` writes the status line and the headers and nothing else, which is
exactly what this tool parses. A file holding a whole response (`curl -si`) also
works: parsing stops at the blank line before the body.

## Using it in CI

```bash
python src/main.py https://staging.example.com --fail-under 90 --json > headers.json
```

Exit 1 fails the step, and `headers.json` names the rule that regressed.

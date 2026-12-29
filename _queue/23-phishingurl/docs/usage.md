# phishingurl - usage

Score a URL for phishing signals, offline, and explain every point.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py https://example.com/login`

score one URL and read the reasons

### `python src/main.py --from-file urls.txt`

score a list, one URL per line

### `cat urls.txt | python src/main.py`

read the list from stdin

### `python src/main.py https://example.tk/login --json`

machine-readable output

### `python src/main.py --fail-over 60 https://example.tk/login`

exit 1 when a URL scores 60 or more


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The score is the sum of the signals, capped at 100: 70+ high, 40-69 medium, 15-39 low, under 15 none.
- Nothing is fetched. This is a static reading of the URL text, not a live check of the site.
- Brand names are matched as whole tokens (`.`, `-` and `_` separate them), so paypal-verify.xyz matches and paypalverify.xyz does not.
- The multi-part public suffixes listed are the common ones, including co.in, org.in and ac.in; an unlisted suffix falls back to the last two labels.
- Use --fail-over in a script: exit 1 when a URL reaches the threshold, 0 when none does, 2 for bad input.

## What it checks

Each row is one signal. The points are added up and the total is capped at 100.

| Signal | Points | Why it matters |
| --- | --- | --- |
| userinfo before the host (`paypal.com@evil.ru`) | 30 | browsers ignore everything before `@`, so the real host is `evil.ru` |
| unusual scheme (`javascript:`, `data:`, `file:`) | 40 | not a web page; a `javascript:` link runs code in the page that contains it |
| brand name in the host, not on its own domain | 25 | `paypal.com.account-verify.tk` is not paypal.com |
| IP address as the host | 25 | a real service uses a name; a raw address is often a throwaway box |
| percent-encoded character in the host | 20 | hides the real name from the eye and from a naive filter |
| punycode or non-ASCII host | 20 | homograph: `xn--pypal-4ve.com` reads as paypal but is not |
| backslash anywhere in the URL | 15 | browsers turn `\` into `/`, so the host can move |
| control character in the URL | 15 | also a way to hide the end of a link from the reader |
| plain `http://` | 12 | the page and the password typed into it travel unencrypted |
| abused TLD (`tk`, `xyz`, `top`, `zip`, ...) | 12 | a large share of phishing is registered on these |
| more than 200 characters | 12 | long URLs push the real host out of view on a phone |
| three or more subdomains in front of the domain | 12 | `secure.login.mybank.example.tk` hides where you really are |
| link to an `.exe`, `.zip`, `.apk`, `.iso` ... | 12 | a link that starts a download instead of showing a page |
| whitespace inside the URL | 10 | pasted or hidden text; browsers strip it and open something else |
| three or more hyphens in the host | 10 | `secure-login-verify-account.com` style names |
| a URL inside the query string | 10 | an open-redirect style link that lands somewhere else |
| port other than 80 or 443 | 8 | no public website is served there |
| no scheme given (read as `http://`) | 8 | the link was pasted without one |
| host longer than 40 characters | 8 | long names hide the part that matters |
| more than 100 characters | 8 | same reason, one step down |
| three or more digits in the host | 6 | `abc12345.com` style throwaway domains |
| phishing keyword in host, path or query | 8 each, 24 max | `login`, `verify`, `secure`, `account`, `wallet`, `billing`, ... |

Risk bands: 70 and above is **high**, 40-69 **medium**, 15-39 **low**, under 15
**none**.

## Scoring a list in CI

```bash
python src/main.py --from-file urls.txt --fail-over 60
```

Exit 1 means at least one URL reached 60. Exit 0 means none did. Exit 2 means a
line could not be read as a URL - the report says which line, and the other
lines are still scored.

## Reading the report

```
http://paypal.com.account-verify.tk/login
  score 73/100  risk high
    +25  brand name "paypal" in the host, but the domain is account-verify.tk
    +24  phishing keywords in the URL: login, verify, account
    +12  plain http: the page is served without TLS
    +12  TLD .tk carries a lot of phishing
```

The score is a hint. The reasons are the useful part: a long newsletter link
with `account` in it scores 20 and is not phishing, and the report shows you why.

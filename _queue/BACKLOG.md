# Backlog

Tools queued for the days after the current batch. Grouped the way the repo is
grouped; difficulty is about the amount of work, not the value.

## Networking

`urlcheck`, `subnet` and `sitehealth` are built; the ones below are not.

| Tool | What it will do | Difficulty |
| --- | --- | --- |
| brokenlinks | crawl one page and report every 4xx/5xx link it finds | medium |
| healthcheck | multi-site status board with latency and a summary line | medium |

## Developer Tools

`sitemap` and `robots` are in `_queue/`; the ones below are not.

| Tool | What it will do | Difficulty |
| --- | --- | --- |
| robots | fetch and parse robots.txt: allowed paths, sitemaps, wildcards | medium |
| sitemap | validate a sitemap.xml: URL count, duplicates, bad entries | medium |
| seoaudit | title, meta description, headings, alt text and load size for one page | medium |
| minifier | strip whitespace and comments from HTML and CSS, with a size report | easy |

## Automation

`renamer` and `dupfind` are built; the ones below are not.

| Tool | What it will do | Difficulty |
| --- | --- | --- |
| folderbackup | timestamped zip of a folder with a checksum and a restore listing | medium |
| organizer | sort a messy folder into folders by extension, with a dry run | easy |
| sitebackup | archive a website's public pages for offline reading | hard |
| watchdir | run a command when files in a folder change, without a daemon | medium |

## Cyber Security

`sslmon`, `passaudit`, `hashcheck` and `logscan` are built; the ones below are not.

| Tool | What it will do | Difficulty |
| --- | --- | --- |
| secaudit | server hardening checklist: sshd config, open ports, world-writable files | hard |
| headers | security headers check: CSP, HSTS, X-Frame-Options, with a score | easy |
| phishingurl | score a URL for phishing signals and explain every point it added | medium |
| logsum | summarise auth.log: failed logins, source IPs, successful logins after failures | medium |

## Daily Utilities

| Tool | What it will do | Difficulty |
| --- | --- | --- |
| qrcode | generate a QR code as PNG or terminal blocks, no dependencies | medium |
| taxcalc | income tax under the new and old regimes, side by side | medium |
| datediff | working days between two dates, with holidays | easy |
| currency | offline currency conversion from a rates file you control | easy |

## AI Tools

Local-first only: these use a local model or no model at all, and never require an
API key to be committed anywhere.

`aitext` and `docask` are built. Still planned:

| Tool | What it will do | Difficulty |
| --- | --- | --- |
| logtriage | cluster log lines and label the unusual ones, using simple statistics | hard |
| aierror | explain a stack trace or error log in plain language, locally | medium |
| grammarly | grammar and clarity suggestions through a local model | medium |

# Changelog

The collection's own history. Each tool also has its own `CHANGELOG.md`.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `hashcheck` published: create and verify sha256 manifests that `sha256sum` also understands.
- `linuxhealth` published: one screen, one command, is this Linux box healthy.
- `_queue/` holds the 20 candidates waiting for their day.
- `_queue/22-robots` queued: parse a robots.txt per RFC 9309, report what is
  wrong with it, and test whether a path is allowed for a given crawler.
- Root `CONTRIBUTING.md`, `SECURITY.md`, `CODEOWNERS`, issue and pull request
  templates, and a Dependabot configuration.
- `docs/release-policy.md`.

### Changed
- The daily publish is described honestly: it runs from the `schedule:` trigger in
  `daily-publish.yml`, and the external publisher named in that file remains
  unverified.

### Security
- The demo renderer no longer runs `meta.json` through a shell.
- The publisher validates a candidate before moving it, and rolls back on failure.
- Each tool installs under its own module name, so two tools no longer collide.

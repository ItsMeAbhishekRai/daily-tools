# Changelog

All notable changes to secaudit are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## Unreleased

Nothing yet.

## [0.1.0] - 2027-01-02

### Added

- Reads sshd_config the way sshd does: first value wins, Include and drop-ins followed in order
- Flags PermitRootLogin, PasswordAuthentication, PermitEmptyPasswords, X11Forwarding, MaxAuthTries, Protocol 1, PubkeyAuthentication no, and a world-writable config
- Reports the OpenSSH defaults when a directive is simply absent, so silence is not mistaken for safe
- Parses listening TCP sockets from /proc/net/tcp and /proc/net/tcp6 (IPv4 and IPv6), or from a file in the same format
- Calls out risky listeners - telnet, FTP, rsh, the Docker API, exposed MySQL, PostgreSQL, Redis, MongoDB, memcached, VNC, RDP - and downgrades the ones bound to loopback
- Walks one directory for world-writable files and directories, bounded by entries and depth, never following symlinks
- Raises a world-writable authorized_keys, sudoers or cron entry to High, because that is a route to root
- A 0-100 hardening score, a per-severity count, and an exit code you can use in a cron job or CI step
- Text or JSON output; every finding carries a code, a location, a consequence and a fix

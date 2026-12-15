# Security review — logsum

Reviewed 2026-12-16 as part of the daily development run.

| Area | Finding |
|---|---|
| Command injection | No shell, no `subprocess`, no `eval`/`exec`. Nothing from the log is ever executed. |
| Path traversal | The only path is the argument you pass. Nothing is written, and no path is built from log content. |
| Unsafe file operations | The tool opens one file read-only, in text mode, with `errors="replace"`, and writes nothing anywhere. |
| Credential exposure | Usernames are reported; passwords and keys never appear in an sshd log and are not extracted. The tool prints no secret and stores none. |
| Network | No network access of any kind. |
| Input validation | `--top` and `--threshold` must be at least 1. A missing file and input with no sshd lines both exit 2 with a message, not a traceback. |
| Resource exhaustion | The input is streamed; memory is bounded by the number of distinct addresses and usernames, not by the file size. Counters only. |
| Unsafe defaults | Nothing is written, deleted or renamed, so there is no destructive default to guard. Exit 1 signals a finding without failing silently. |
| Error handling | File errors, bad arguments and empty input each produce a one-line message and exit 2. No bare `except`. |

Not in scope, stated plainly: this tool reads what sshd wrote. It does not verify
that the log is authentic, complete or untampered, and it makes no attempt to
block, ban or act on any address it reports.

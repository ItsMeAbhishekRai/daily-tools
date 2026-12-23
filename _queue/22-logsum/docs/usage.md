# logsum - usage

Summarise an SSH auth log: who failed, who got in, and who got in after failing.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py auth.log`

summarise a log file

### `python src/main.py auth.log --top 10`

ten rows per table

### `python src/main.py auth.log --threshold 3`

call an address a repeat offender after 3 failures

### `python src/main.py auth.log --json`

machine-readable report

### `sudo journalctl -u ssh --no-pager | python src/main.py`

read from stdin instead


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The log is attacker-influenced input on a compromised machine, so the parser is bounded: a 4096-character line limit, a 20 000-address tracking cap and a `--top` ceiling of 500.
- An address is `SUSPICIOUS` when it has at least one accepted login and at least one failed attempt. `after_failure` says whether the login came after the first failure in file order, which is why the tool reads the log in order.
- A missing address, or one that is not a valid IP, is counted in `bad_ip` and left out of every table rather than being trusted.
- Lines mentioning `sshd` that carry no security event (session opened, connection closed) are counted as `ignored`, not as parse failures.
- Exit code 1 means the `SUSPICIOUS` table is non-empty: an address failed and then logged in. Exit 0 means no address logged in after failing. Exit 2 means the arguments were rejected, the file could not be read, or the file held no sshd events at all.

# passaudit - usage

Score a password, and explain every point it lost.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py --allow-argv 'hunter2'`

score one password

### `python src/main.py --stdin < /dev/tty`

type it without leaving a trace

### `python src/main.py --allow-argv 'Tr0ub4dor&3' --json`

JSON output


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Entropy assumes the password is random over the character set it uses.

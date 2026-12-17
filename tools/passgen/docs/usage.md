# passgen - usage

Strong passwords and passphrases from secrets, with the real entropy shown.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py`

one 20 character password with its entropy

### `python src/main.py -l 32 -n 5`

five passwords of 32 characters

### `python src/main.py --phrase 6`

a six word passphrase. The built-in list holds 108 words, so each word is
worth about 6.7 bits: six words is ~40 bits, twelve words ~81 bits.

### `python src/main.py --no-entropy`

only the secret


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Entropy assumes the attacker knows your settings - the honest assumption.

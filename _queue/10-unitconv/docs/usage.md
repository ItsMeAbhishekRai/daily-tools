# unitconv - usage

Convert length, mass, temperature and data units from the terminal.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py 5 km mi`

length

### `python src/main.py 37 c f`

temperature

### `python src/main.py 1.5 GB MiB`

data, with the binary units kept separate

### `python src/main.py --list`

every supported unit


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- Temperature is converted by formula; every other category is a factor.

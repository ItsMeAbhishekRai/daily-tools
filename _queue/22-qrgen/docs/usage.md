# qrgen - usage

Generate a QR code as a PNG file or as terminal blocks, with no dependencies.

## Quick start

```bash
python src/main.py --help
python src/main.py "HELLO WORLD"
```

With no `--output` the code is printed as terminal blocks, followed by a summary
line on stderr so the blocks stay clean.

## Options

### `python src/main.py "TEXT"`

Encode the argument and print the code as Unicode half blocks: one character per
module, two module rows per line, four modules of quiet zone all round.

### `python src/main.py "TEXT" -o code.png`

Write an 8-bit greyscale PNG instead of printing blocks. The image is
`(modules + 2 x border) x scale` pixels square. A summary line goes to stdout.

### `python src/main.py -f FILE`

Read the text from a file, or from stdin when `FILE` is `-`. One trailing
newline is stripped, so a file written by `echo` encodes the text and not the
newline. At most 64 KiB is read.

### `python src/main.py "TEXT" -e {L,M,Q,H}`

Error correction level. `L` recovers about 7% of the code, `M` 15% (the default),
`Q` 25% and `H` 30%. Higher levels make the code bigger; use `H` for something
printed and handled, `L` for something displayed once.

### `python src/main.py "TEXT" -s 8 -b 4`

`--scale` is pixels per module in the PNG (1-64, default 8). `--border` is the
quiet zone in modules (0-16, default 4, the standard minimum). The two together
are capped at 4096 pixels wide.

### `python src/main.py "TEXT" --ascii`

Draw with `##` for a dark module instead of Unicode half blocks. Use it on a
terminal that cannot show U+2580, U+2584 and U+2588.

### `python src/main.py "TEXT" --mode {auto,numeric,alnum,byte}`

`auto` (the default) picks the most compact mode the text allows: digits use
numeric, the QR alphanumeric set (0-9, A-Z, space and `$%*+-./:`) uses
alphanumeric, anything else is UTF-8 bytes. Forcing a mode that cannot carry the
text is an error rather than a silently mangled code.

### `python src/main.py "TEXT" --mask 0..7`

Force a mask instead of choosing the one with the lowest penalty. Useful when
comparing output with another encoder.

### `python src/main.py "TEXT" --json`

Print the summary as JSON instead of text:

```json
{
  "version": 1,
  "ecc": "M",
  "mask": 0,
  "mode": "alnum",
  "modules": 21,
  "data_codewords": 16,
  "ecc_codewords": 10
}
```

With `--output` the JSON also carries `png` and `bytes`.

### `python src/main.py "TEXT" --quiet`

Suppress the summary line. Useful in a script where only the PNG matters.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

Exit code 1 means the text does not fit: it is longer than the largest code at
that error correction level (2953 bytes at L, 2331 at M, 1663 at Q, 1273 at H).
Exit code 2 covers an empty input, a scale or border out of range, a mode that
cannot carry the text, an unreadable or non-UTF-8 file, and an image that would
exceed 4096 pixels.

## Notes

- Output is deterministic: the same text, level and options always produce the
  same matrix and the same PNG bytes. Nothing is random and nothing is time
  dependent.
- `--scale` and `--border` are checked before the matrix is built, so a bad
  combination fails in milliseconds.
- A UTF-8 payload is counted in bytes, not characters: "ééé" is 6 bytes.
- Kanji mode is not implemented. Japanese text is encoded as UTF-8 bytes, which
  is a few characters larger than the specialised Kanji mode but always valid.
- Micro QR and structured append are not implemented.
- The PNG is greyscale, unfiltered and zlib-compressed at level 9. It carries no
  metadata, so nothing about your machine ends up in the file.

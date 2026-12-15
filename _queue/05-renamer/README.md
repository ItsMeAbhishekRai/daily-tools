# renamer

![demo](docs/demo.gif)

[![tools CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml)

Bulk renaming is the one file operation people get wrong once and then never
trust again. `renamer` shows you the full mapping first, refuses to overwrite
anything, renames in two phases so name swaps cannot destroy a file, and can
write an undo file.

```
$ renamer ~/photos -p "trip_{n:03d}"
4 file(s) in /home/me/photos

  IMG_0441.JPG  ->  trip_001.JPG
  IMG_0442.JPG  ->  trip_002.JPG
  IMG_0443.JPG  ->  trip_003.JPG
  IMG_0444.JPG  ->  trip_004.JPG

this was a dry run - add --apply to do it
```

## Usage

```bash
renamer ~/photos -p "trip_{n:03d}"                  # look first
renamer ~/photos -p "trip_{n:03d}" --apply          # do it
renamer ./logs -p "{stem}-2026{ext}" -e log         # only .log files
renamer . -p "img_{n:02d}{ext}" -s 10 --apply       # start counting at 10
renamer . -p "p{n}{ext}" --apply --undo-file undo.json
```

## Pattern fields

| field | meaning |
| --- | --- |
| `{n}` | running number, format it like `{n:03d}` |
| `{stem}` | original name without extension |
| `{ext}` | original extension, dot included |
| `{name}` | original full name |

A pattern that produces no extension keeps the original one, so
`-p "photo_{n:03d}"` on `IMG_0441.JPG` gives `photo_001.JPG`.

## Safety rules

1. dry-run is the default, always
2. a target that already exists is refused, not overwritten
3. two files that would land on the same name are refused
4. renames happen in two phases, so `a -> b` and `b -> a` both work
5. `--undo-file` records the reverse mapping

## License

MIT

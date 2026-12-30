# folderbackup - usage

Zip a folder with a timestamp, get its sha256, and list or verify the result.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py photos`

zip the photos folder, named photos-<timestamp>.zip

### `python src/main.py photos --dry-run`

see what would be archived, write nothing

### `python src/main.py photos --out /mnt/backup --exclude '*.tmp' --exclude cache`

write elsewhere, skipping temp files and the cache folder

### `python src/main.py photos --reproducible --name nightly.zip`

a fixed name and a checksum that only changes when the content does

### `python src/main.py --list backups/photos-20261221-093000.zip`

list the contents and flag any unsafe member name

### `python src/main.py --verify backups/photos-20261221-093000.zip`

decompress every member and check its CRC

### `python src/main.py notes --json`

machine-readable summary of the backup


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The archive is written next to you by default; `--out` sends it elsewhere.
- Skipped files are reported with a reason and a count, never silently dropped.
- `--reproducible` fixes member timestamps at 1980-01-01, so the sha256 of an unchanged tree is stable across runs and machines.
- `--list` and `--verify` read an archive; they never write or extract.
- This tool makes no network calls and reads no credentials.

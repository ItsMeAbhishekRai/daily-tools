# folderbackup - usage

Back up a folder to a timestamped zip, then prove the copy is intact.

## Quick start

```bash
python src/main.py --help
```

## Options

### `python src/main.py backup FOLDER`

archive a folder into backup-<name>-<time>.zip

### `python src/main.py backup FOLDER -o OUT.zip`

choose the archive path

### `python src/main.py backup FOLDER --exclude node_modules --exclude '*.pyc'`

skip a folder prefix, a name or a glob, repeatable

### `python src/main.py backup FOLDER --dry-run`

show what would be archived, write nothing

### `python src/main.py backup FOLDER --max-mb 512 --max-files 20000`

refuse a folder over the limits instead of filling the disk

### `python src/main.py verify OUT.zip`

re-hash every file against the stored manifest

### `python src/main.py list OUT.zip`

show the stored files with sizes and dates


## Exit codes

| code | meaning |
| --- | --- |
| 0 | success |
| 1 | the tool ran but reported a problem |
| 2 | bad arguments, or the input could not be read |

## Notes

- The archive keeps each file's modification time and permission bits, so a restore keeps them too
- `_backup_manifest.sha256` inside the archive is in `sha256sum` format: after extracting, `sha256sum -c _backup_manifest.sha256` works, and so does the collection's `hashcheck`
- Empty folders are not stored: the zip holds files, and a folder with no files has nothing to restore
- This is a copy, not a rotation policy: old archives are never deleted for you

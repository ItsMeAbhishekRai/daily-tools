# dirstat

![demo](docs/demo.gif)

[![tools CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml)

`du -sh * | sort -h` gives you sizes but no order you can read at a glance, and
it follows into folders you did not ask about. `dirstat` shows the biggest
entries in one folder with a bar, sorted, in one screen.

```
$ dirstat ~/Downloads --top 5
dirstat /home/me/Downloads  (2.4G in 5 entries)

################   1.6G  iso/
#######          742.1M  videos/
#                 96.4M  photos/
-                  1.2M  notes.pdf
-                  8.0K  todo.txt
```

## Usage

```bash
python -m dirstat.cli                 # current folder
python -m dirstat.cli /var/log --top 20
```

## Notes

- symlinks are counted by their own size, never followed
- unreadable files are skipped instead of raising
- folders are measured recursively, which is why the first run on a big
  folder takes a moment

## License

MIT

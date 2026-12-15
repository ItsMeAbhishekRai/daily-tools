# hashcheck

![demo](docs/demo.gif)

[![tools CI](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml/badge.svg)](https://github.com/ItsMeAbhishekRai/daily-tools/actions/workflows/tools-ci.yml)

`sha256sum` writes manifests, but reading its output when a file has changed is
guesswork: you get `FAILED` and no reason. `hashcheck` says which file is
missing, which changed, and shows both hashes so you can see it yourself.

```
$ hashcheck -c *.iso > SHA256SUMS
$ hashcheck -f SHA256SUMS
OK    ubuntu.iso
MISS  debian.iso
FAIL  mint.iso
      expected 9f86d081...b0f00a08
      actual   e3b0c442...52b855
2 checked, 2 failed
```

## Usage

```bash
hashcheck --create file1 file2 > SHA256SUMS   # write a manifest
hashcheck -f SHA256SUMS                       # verify it
hashcheck -f SHA256SUMS -d /mnt/usb           # verify against another folder
hashcheck -f SHA256SUMS -q                    # only show problems
sha256sum -c SHA256SUMS                       # the manifest also works there
```

## Exit codes

| code | meaning |
| --- | --- |
| 0 | every file matched |
| 1 | at least one file missing, unreadable or changed |
| 2 | bad arguments, or no checksums in the manifest |

## Notes

The manifest format is plain `sha256sum` output, so files you already have
keep working both ways.

## License

MIT

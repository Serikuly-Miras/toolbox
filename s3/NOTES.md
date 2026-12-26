## Photos

```fish
uv run photos.py push --dry-run
uv run photos.py push
uv run photos.py pull UUF08832
uv run photos.py pull -f picks.txt
uv run photos.py pull UUF08832 --list

uv run photos.py unfinished
uv run photos.py unfinished --clean
```

- Files are compared by key and size only, not contents. A changed size overwrites.
- Transfers are checksummed; `--no-checksums` turns that off if the provider rejects it.
- Ctrl-C keeps finished files; rerun to continue.
- Progress line: `done` is fully received files, `now` is the speed over the last 10 s.

## Archive

```fish
./archive.sh backup /Volumes/DRIVE --tag drive
./archive.sh snapshots --tag drive
./archive.sh ls latest --tag drive /Volumes/DRIVE/docs
./archive.sh find '*.psd'

./archive.sh restore latest --tag drive --include /Volumes/DRIVE/docs --target ~/restore

./archive.sh dump latest --tag drive /Volumes/DRIVE/notes.txt > notes.txt
```

- Restic stores absolute paths, so keep a drive's volume name stable between backups.
- Reruns upload only what changed. Old snapshots stay until `forget --prune`.

Export lossless AVIFs with exif data and a title (a-z, 0-9, -) from darktable into `darktable/`.

## Gallery

```fish
uv run gallery.py
uv run gallery.py --force
```

## Instagram

```fish
uv run instagram.py
uv run instagram.py --full-res
```

- Writes a folder per post in `gallery.toml` to `instagram/`, with its `tags.txt`.
- `--full-res` adds TIFFs at the photos' own resolution.

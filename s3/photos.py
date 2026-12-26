import truststore

truststore.inject_into_ssl()

import argparse
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import transfer
from transfer import human

PUSH_FROM = Path.home() / "Desktop/photo"
PULL_TO = Path.home() / "Downloads/fetched"


def push(a: argparse.Namespace) -> bool:
    src = a.src.expanduser().resolve()
    if not src.is_dir():
        sys.exit(f"no such folder: {src}")
    sizes = {
        p.relative_to(src).as_posix(): p.stat().st_size
        for p in src.rglob("*")
        if p.is_file() and not any(x.startswith(".") for x in p.relative_to(src).parts)
    }

    s3, bucket = transfer.connect(a.checksums)
    remote = transfer.remote_sizes(s3, bucket)
    todo = {k: s for k, s in sizes.items() if remote.get(k) != s}

    print(
        f"{src} -> {bucket}: {len(sizes)} files, {len(sizes) - len(todo)} already there,"
        f" {len(todo)} to upload ({human(sum(todo.values()))})"
    )
    if n := len(transfer.unfinished(s3, bucket)):
        print(f"\x1b[33m{n} unfinished uploads, see: photos.py unfinished\x1b[0m")
    if a.dry_run:
        for k in sorted(todo):
            print("  ", k)
    if a.dry_run or not todo:
        return True

    def upload(tm, key, subscribers):
        tm.upload(str(src / key), bucket, key, subscribers=subscribers)

    return transfer.run(s3, todo, upload)


def matches(key: str, query: str) -> bool:
    name = key.rsplit("/", 1)[-1]
    return name == query if "." in query else name.startswith(query + ".")


def pull(a: argparse.Namespace) -> bool:
    queries = a.names + (a.from_file.read_text().split() if a.from_file else [])
    if not queries:
        sys.exit("give names or --from-file")
    out = a.out.expanduser().resolve()

    s3, bucket = transfer.connect(a.checksums)
    remote = transfer.remote_sizes(s3, bucket)
    found = {k: s for k, s in remote.items() if any(matches(k, q) for q in queries)}
    missing = {q for q in queries if not any(matches(k, q) for k in found)}
    todo = {
        k: s
        for k, s in found.items()
        if not ((out / k).is_file() and (out / k).stat().st_size == s)
    }

    print(
        f"{bucket} -> {out}: {len(found)} matched ({human(sum(found.values()))}),"
        f" {len(todo)} to download"
    )
    for k, s in sorted(found.items()):
        print(f"   {human(s):>10}  {k}{'' if k in todo else '  (have)'}")
    for q in sorted(missing):
        print(f"\x1b[33m   not found: {q}\x1b[0m")
    if a.list or not todo:
        return not missing

    def download(tm, key, subscribers):
        (out / key).parent.mkdir(parents=True, exist_ok=True)
        tm.download(bucket, key, str(out / key), subscribers=subscribers)

    return transfer.run(s3, todo, download) and not missing


def unfinished(a: argparse.Namespace) -> bool:
    s3, bucket = transfer.connect()
    uploads = transfer.unfinished(s3, bucket)
    cutoff = datetime.now(UTC) - timedelta(hours=a.min_age)
    print(f"{bucket}: {len(uploads)} unfinished uploads")
    for u in uploads:
        ref = {"Bucket": bucket, "Key": u["Key"], "UploadId": u["UploadId"]}
        size = sum(
            part["Size"]
            for page in s3.get_paginator("list_parts").paginate(**ref)
            for part in page.get("Parts", [])
        )
        clean = a.clean and u["Initiated"] <= cutoff
        if clean:
            s3.abort_multipart_upload(**ref)
        started = u["Initiated"].astimezone()
        note = "  (removed)" if clean else "  (kept, too recent)" if a.clean else ""
        print(f"   {started:%Y-%m-%d %H:%M}  {human(size):>10}  {u['Key']}{note}")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(required=True)

    p = sub.add_parser("push", help="upload new/changed photos")
    p.add_argument("src", type=Path, nargs="?", default=PUSH_FROM)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=push)

    p = sub.add_parser("pull", help="download photos by name")
    p.add_argument("names", nargs="*")
    p.add_argument("-f", "--from-file", type=Path, help="names from a file")
    p.add_argument("-o", "--out", type=Path, default=PULL_TO)
    p.add_argument("--list", action="store_true", help="show matches only")
    p.set_defaults(func=pull)

    for p in sub.choices.values():
        p.add_argument("--no-checksums", dest="checksums", action="store_false")

    p = sub.add_parser("unfinished", help="show or clean broken multipart uploads")
    p.add_argument("--clean", action="store_true", help="remove them")
    p.add_argument("--min-age", type=float, default=24, help="hours (default: 24)")
    p.set_defaults(func=unfinished)

    a = ap.parse_args()
    sys.exit(0 if a.func(a) else 1)


if __name__ == "__main__":
    main()

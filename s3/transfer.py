import shutil
import threading
import time
import tomllib
from pathlib import Path

import boto3
from botocore.config import Config
from s3transfer.manager import TransferConfig, TransferManager
from s3transfer.subscribers import BaseSubscriber

CONFIG = Path.home() / ".config/toolbox/s3/s3.toml"
PROVIDER = "hetzner-nbg1"
STREAMS = 32
CHUNK = 16 * 1024**2


def human(n: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TiB"


def connect(checksums: bool = True):
    when = "when_supported" if checksums else "when_required"
    p = tomllib.loads(CONFIG.read_text())["providers"][PROVIDER]
    s3 = boto3.client(
        "s3",
        endpoint_url=p["endpoint"],
        region_name=p["region"],
        aws_access_key_id=p["access_key"],
        aws_secret_access_key=p["secret_key"],
        config=Config(
            request_checksum_calculation=when,
            response_checksum_validation=when,
            retries={"max_attempts": 5, "mode": "standard"},
            max_pool_connections=STREAMS,
        ),
    )
    return s3, p["bucket"]


def remote_sizes(s3, bucket: str) -> dict[str, int]:
    return {
        o["Key"]: o["Size"]
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket)
        for o in page.get("Contents", [])
    }


def unfinished(s3, bucket: str) -> list[dict]:
    return [
        u
        for page in s3.get_paginator("list_multipart_uploads").paginate(Bucket=bucket)
        for u in page.get("Uploads", [])
    ]


class Stats:
    def __init__(self, files: int, total: int):
        self.lock = threading.Lock()
        self.files, self.total = files, total
        self.sent = self.done_files = self.done_bytes = 0
        self.failed: list[str] = []
        self.start = time.monotonic()
        self.window: list[tuple[float, int]] = []

    def line(self) -> str:
        now = time.monotonic()
        el = now - self.start
        self.window = [(t, s) for t, s in self.window if now - t <= 10] + [
            (now, self.sent)
        ]
        t0, s0 = self.window[0]
        cur = (self.sent - s0) * 8 / (now - t0) / 1e6 if now > t0 else 0
        avg = self.sent * 8 / el / 1e6 if el else 0
        eta = (
            f"{max(0, self.total - self.sent) * 8 / avg / 1e6 / 60:.0f} min"
            if avg
            else "?"
        )
        return (
            f"files {self.done_files}/{self.files}"
            f" | done {human(self.done_bytes)} / {human(self.total)}"
            f" | now {cur:.0f} / avg {avg:.0f} Mbit/s | {el / 60:.1f} min, eta {eta}"
        )


class Progress(BaseSubscriber):
    def __init__(self, stats: Stats, key: str, size: int):
        self.stats, self.key, self.size = stats, key, size

    def on_progress(self, future, bytes_transferred, **kwargs):
        with self.stats.lock:
            self.stats.sent += bytes_transferred

    def on_done(self, future, **kwargs):
        with self.stats.lock:
            try:
                future.result()
                self.stats.done_files += 1
                self.stats.done_bytes += self.size
            except Exception as e:  # noqa: BLE001
                self.stats.failed.append(f"{self.key}: {type(e).__name__}: {e}")


def run(s3, sizes: dict[str, int], submit) -> bool:
    stats = Stats(len(sizes), sum(sizes.values()))
    tm = TransferManager(
        s3,
        TransferConfig(
            multipart_threshold=CHUNK,
            multipart_chunksize=CHUNK,
            max_request_concurrency=STREAMS,
        ),
    )
    for key in sorted(sizes, key=sizes.get, reverse=True):
        submit(tm, key, [Progress(stats, key, sizes[key])])

    stop = threading.Event()

    def tick():
        while not stop.wait(2):
            width = shutil.get_terminal_size().columns - 1
            print("\r\x1b[2K" + stats.line()[:width], end="", flush=True)

    threading.Thread(target=tick, daemon=True).start()
    try:
        tm.shutdown()
    except KeyboardInterrupt:
        print("\ninterrupted — finished files are kept; rerun to continue")
        raise SystemExit(130) from None
    finally:
        stop.set()
    print("\r\x1b[2K" + stats.line())
    for f in stats.failed:
        print("FAILED", f)
    return not stats.failed

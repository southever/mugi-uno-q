"""Fetch the locked Arduino ARM64 payload once, before installing by USB."""

import argparse
import hashlib
import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ASSETS = Path(__file__).resolve().parents[1] / "pet" / "assets"


def matches(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def prepare(check=False):
    def one(entry):
        path = ASSETS / entry["file"]
        if matches(path, entry["sha256"]):
            return
        if check:
            raise ValueError(f"文件缺失或校验失败 {path.name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".tmp")
        for attempt in range(3):
            try:
                with urlopen(entry["url"], timeout=40) as source, part.open("wb") as target:
                    shutil.copyfileobj(source, target)
                if not matches(part, entry["sha256"]):
                    raise ValueError(f"下载校验失败 {path.name}")
                part.replace(path)
                return
            except (OSError, ValueError):
                part.unlink(missing_ok=True)
                if attempt == 2:
                    raise
                time.sleep(1 + attempt)

    files = json.loads((ASSETS / "runtime.lock.json").read_bytes())
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, files))
    print(f"离线依赖 {len(files)} 项均已校验")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    prepare(parser.parse_args().check)

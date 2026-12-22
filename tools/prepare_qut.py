"""Collect two entire subject-unspecified categories from the QUT Code Network collection.

The independent Korean heart check and the horns comparison use no selection by
model output. Only the aggregate report is part of the release.
"""

import argparse
import hashlib
import io
import json
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageOps

REV = "f4d9164b6e42175f921579dc11f8654b4f4c7ccc"
BASE = "https://huggingface.co"
DS = "/datasets/CNGR/CN_Gesture_Recognition"
TARGET = "heart_fingers"
NEGATIVE = "horns_sign"


def download(url, limit):
    for n in range(4):
        try:
            with urlopen(url, timeout=65) as r:
                data = r.read(limit + 1)
            assert len(data) <= limit
            return data
        except OSError:
            if n == 3:
                raise
            time.sleep(n + 1)


def build(path):
    cache = path.parent / "qut"
    cache.mkdir(exist_ok=True, parents=True)
    files = []
    for label, total in ((TARGET, 69), (NEGATIVE, 70)):
        rows = json.loads(download(f"{BASE}/api{DS}/tree/{REV}/{label}", 1024**2))
        assert len(rows) == total
        files.extend(rows)

    def get(meta):
        name = meta["path"]
        local = cache / Path(name).name
        data = (
            local.read_bytes()
            if local.is_file()
            else download(f"{BASE}{DS}/resolve/{REV}/{name}", meta["size"])
        )
        assert len(data) == meta["size"]
        if "lfs" in meta:
            assert hashlib.sha256(data).hexdigest() == meta["lfs"]["oid"]
        else:
            assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == meta["oid"]
        if not local.is_file():
            local.write_bytes(data)
        with Image.open(io.BytesIO(data)) as source:
            img = ImageOps.exif_transpose(source).convert("RGB")
            img.thumbnail((640, 640), Image.Resampling.LANCZOS)
            stream = io.BytesIO()
            img.save(stream, format="JPEG", quality=95, subsampling=0)
        return stream.getvalue(), hashlib.sha256(data).hexdigest()

    samples = []
    ids = set()
    with ThreadPoolExecutor(max_workers=4) as pool, zipfile.ZipFile(path, "w") as z:
        for i, (data, key) in enumerate(pool.map(get, files)):
            if key in ids:
                continue
            z.writestr(f"{len(samples)}.jpg", data)
            ids.add(key)
            label = files[i]["path"].split("/")[0]
            samples.append(["heart" if label == TARGET else "other", None])
            if (i + 1) % 20 == 0:
                print(i + 1, "of", len(files), flush=True)
        z.writestr(
            "index.json",
            json.dumps(
                dict(
                    source=DS,
                    revision=REV,
                    groups=["heart", "other"],
                    positive=TARGET,
                    comparison=NEGATIVE,
                    prior_to_deduplication=len(files),
                    distinct_files=len(ids),
                    boxes=False,
                    samples=samples,
                )
            ),
        )
    print(len(samples), len(ids), path.stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    build(parser.parse_args().archive)

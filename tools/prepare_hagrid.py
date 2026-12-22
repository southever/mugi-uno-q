"""Recreate a subject-split sample of HaGRID using bounded HTTP ranges.

Source: Alexander Kapitanov et al., HaGRID, subset prepared by Christian Mills.
See the project notices and the original licence before reusing the images.
No private camera data, browser credentials or keys are needed.
"""

import argparse
import hashlib
import json
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

REV = "40b00da827c57b98efb5bc73f5abf49307c713d4"
URL = f"https://huggingface.co/datasets/cj-mills/hagrid-sample-30k-384p/resolve/{REV}/hagrid-sample-30k-384p.zip"
SIZE = 1009688861
TAIL = 7 * 1024**2
PREFERRED = "palm like fist one ok three three2 peace rock".split()
OTHERS = "call dislike four mute peace_inverted stop stop_inverted two_up two_up_inverted".split()
CATEGORIES = PREFERRED + OTHERS


def fetch(start, stop):
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                URL, headers={"Range": f"bytes={start}-{stop - 1}", "Accept-Encoding": "identity"}
            )
            with urllib.request.urlopen(req, timeout=70) as response:
                if (
                    response.status != 206
                    or response.headers.get("Content-Range") != f"bytes {start}-{stop - 1}/{SIZE}"
                ):
                    raise OSError("Unexpected dataset range")
                result = response.read(stop - start + 1)
                if len(result) != stop - start:
                    raise OSError("Incomplete range")
                return result
        except OSError:
            if attempt >= 3:
                raise
            time.sleep(attempt + 1)


def sample(root, first=540, others=220):
    import polars as pl

    root.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=root) as temp:
        subset = Path(temp) / "ranges.zip"
        with subset.open("wb") as f:
            f.seek(SIZE - TAIL)
            f.write(fetch(SIZE - TAIL, SIZE))
            f.seek(0)
            f.write(fetch(0, 3361059))
        with zipfile.ZipFile(subset) as z:
            index = z.infolist()
            parquet = z.read("hagrid-sample-30k-384p/annotations_df.parquet")
        if (
            hashlib.sha256(parquet).hexdigest()
            != "c011faf0c0db4cfe848a6853ecc45f695894688a520320a35b2e80eccb895c85"
        ):
            raise ValueError("HaGRID annotation file changed")
        labels = {
            r.pop("__index_level_0__"): r for r in pl.read_parquet(parquet).iter_rows(named=True)
        }

        def grab(name):
            files = [
                f
                for f in index
                if f"/train_val_{name}/" in f.filename and f.filename.endswith(".jpg")
            ]
            n = first if name in PREFERRED else others
            assert 0 < n < len(files)
            end = files[n].header_offset
            files = files[:n]
            target = root / name
            target.mkdir(exist_ok=True)
            missing = next(
                (j for j, f in enumerate(files) if not (target / Path(f.filename).name).exists()),
                None,
            )
            if missing is not None:
                start = files[missing].header_offset
                with subset.open("r+b") as dst:
                    dst.seek(start)
                    dst.write(fetch(start, end))
                with zipfile.ZipFile(subset) as z:
                    for f in files[missing:]:
                        data = z.read(f.filename)
                        (target / Path(f.filename).name).write_bytes(data)
            print(name, len(files), flush=True)
            return [Path(f.filename).stem for f in files]

        with ThreadPoolExecutor(3) as pool:
            selected = {key: labels[key] for keys in pool.map(grab, CATEGORIES) for key in keys}
        (root / "labels.json").write_text(json.dumps(selected), encoding="utf8")
        print("selected", len(selected), "subjects", len({k["user_id"] for k in selected.values()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--initial", action="store_true")
    args = parser.parse_args()
    sample(args.root, 130, 42) if args.initial else sample(args.root)

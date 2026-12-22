"""Download only the public regression inputs. See THIRD_PARTY.md before reuse."""

import argparse
import hashlib
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

from prepare_hagrid import SIZE, TAIL, fetch

MP = "https://storage.googleapis.com/mediapipe-assets/"
HEART = "https://raw.githubusercontent.com/shuindec/Emblems/f3f7972f659e32d94ec8e91dd4213d01f8cb8554/web_image_scraper/outputs/dataset_raw/2-finger-heart/2-finger-heart_09d3edb3.jpg"
DIRECT = {
    "fist": MP + "fist.jpg",
    "one": MP + "pointing_up.jpg",
    "two": MP + "victory.jpg",
    "face": MP + "portrait.jpg",
    "thumb": MP + "thumb_up.jpg",
    "blank": MP + "cats_and_dogs.jpg",
    "heart": HEART,
}
ARCHIVE = {
    "ok": "004fac40-47b8-4b32-b8a4-cb29c8d0946f",
    "palm": "00678a87-6fbc-45ed-b753-c4acbe8f3304",
    "three": "0035c780-f055-4a42-9da9-4c02df40f634",
}
SHA = {
    "blank": "a2eaa7ad3a1aae4e623dd362a5f737e8a88d122597ecd1a02b3e1444db56df9c",
    "fist": "43fa1cabf3f90d574accc9a56986e2ee48638ce59fc65af1846487f73bb2ef24",
    "one": "ecf8ca2611d08fa25948a4fc10710af9120e88243a54da6356bacea17ff3e36e",
    "face": "a6f11efaa834706db23f275b6115058fa87fc7f14362681e6abe14e82749de3e",
    "thumb": "5d673c081ab13b8a1812269ff57047066f9c33c07db5f4178089e8cb3fdc0291",
    "two": "84cb8853e3df614e0cb5c93a25e3e2f38ea5e4f92fd428ee7d867ed3479d5764",
    "heart": "382b4d820bc5001368af370de21fa7eac4ab11c2fdea84db15f39c1ca30e16e9",
    "ok": "84364b44b14a81251597602ab9244c1ac85981da6262494a54a12e9b3ad35f88",
    "palm": "c7da21d25c3c0877bfc5958e2f9ff21fdc840221cab7dbcf017bf8b319b23aed",
    "three": "93908a6ba41b9fdf8e742b2be80df4eace0e5df35300544d78b1fcf3675db1da",
}


def prepare(root, check):
    root.mkdir(exist_ok=True, parents=True)

    def verify(name, data):
        if hashlib.sha256(data).hexdigest() != SHA[name]:
            raise ValueError("Fixture hash mismatch: " + name)

    missing = []
    for name in SHA:
        path = root / f"{name}.jpg"
        if path.exists() or check:
            verify(name, path.read_bytes())
        else:
            missing.append(name)

    def save(name, data):
        verify(name, data)
        (root / f"{name}.jpg").write_bytes(data)

    def direct(name):
        with urlopen(DIRECT[name], timeout=40) as f:
            save(name, f.read())

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(direct, [k for k in missing if k in DIRECT]))
    need = [k for k in missing if k in ARCHIVE]
    if need:
        with tempfile.TemporaryFile() as fp:
            fp.seek(SIZE - TAIL)
            fp.write(fetch(SIZE - TAIL, SIZE))
            with zipfile.ZipFile(fp) as z:
                index = z.infolist()
                for k in need:
                    i = next(
                        i
                        for i, f in enumerate(index)
                        if f.filename.endswith("/" + ARCHIVE[k] + ".jpg")
                    )
                    start = index[i].header_offset
                    fp.seek(start)
                    fp.write(fetch(start, index[i + 1].header_offset))
                    save(k, z.read(index[i]))
    print("10 public fixtures verified.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    prepare(args.output, args.check)

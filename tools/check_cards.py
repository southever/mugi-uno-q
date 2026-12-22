"""Reproject printed and phone card rasters onto synthetic camera frames. Test real acknowledgements."""

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import httpx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pet/python"))
from cards import CARDS, MULTIPLE, CardReader  # noqa: E402
from light import balance  # noqa: E402


def load(path):
    return cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)


def photo(image, rotation=0, low=False):
    image = np.rot90(image, rotation)
    h, w = image.shape[:2]
    frame = cv2.warpPerspective(
        image,
        cv2.getPerspectiveTransform(
            np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]),
            np.float32([[158, 18], [438, 61], [461, 307], [169, 338]]),
        ),
        (640, 360),
        borderValue=(106, 133, 148),
    )
    frame = cv2.GaussianBlur(frame, (3, 3), 0.6)
    if low:
        frame = cv2.convertScaleAbs(frame, alpha=0.18)
    return jpeg(frame)


def jpeg(frame):
    return cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 81])[1].tobytes()


def generate():
    paper = ROOT / ".local/cards"
    photos = sorted((ROOT / "dist/口袋卡/手机图片").glob("*.png"))
    assert len(photos) == len(CARDS)
    reader = CardReader()
    scenes = {}
    for i, (code, phone) in enumerate(zip(CARDS, photos, strict=True)):
        for family, img in (("paper", load(paper / f"paper-{code}.png")), ("phone", load(phone))):
            for turn in range(4):
                for low in (False, True):
                    scene = photo(img, turn, low)
                    raw = cv2.imdecode(np.frombuffer(scene, np.uint8), cv2.IMREAD_COLOR)
                    assert reader.read(balance(raw)[0]) == code
                    if turn == i % 4 and low == (i % 2 == 0):
                        scenes[code, family] = scene
    both = np.full((360, 640, 3), 130, dtype=np.uint8)
    both[55:305, 40:290] = cv2.resize(load(photos[0]), (250, 250))
    both[55:305, 350:600] = cv2.resize(load(photos[2]), (250, 250))
    assert reader.read(both) == MULTIPLE
    scenes[MULTIPLE, "pair"] = jpeg(both)
    print("96 projected views decoded. Multi-card frame suppressed.", flush=True)
    return scenes


def verify(api, scenes):
    def state():
        return api.get("/state").raise_for_status().json()

    before = state()
    assert before["app"] == "mugi/1" and before["mcu"]["online"]
    assert before["pet"]["vision"] and not before["pet"]["focus"] and not before["pet"]["game"]
    assert before["vision"]["camera"] is None and not before["vision"]["direct"]
    assert before["vision"]["engine"] == "ready"
    records = []
    expected = [(MULTIPLE, "pair", None, 0)]
    for family in ("paper", "phone"):
        expected.extend(
            [
                (7, family, "pet", 0),
                (14, family, "yarn", 0),
                (21, family, "stars", 0),
                (42, family, "idle", 0),
                (28, family, "focus", 60),
                (42, family, "idle", 0),
                (35, family, "focus", 1500),
                (42, family, "idle", 0),
            ]
        )
    try:
        for code, kind, pose, duration in expected:
            init = state()
            t = time.monotonic()
            delay = None
            hold = 3.6 if code == 7 else 1.4
            while time.monotonic() - t < hold:
                api.post(
                    "/frame", content=scenes[code, kind], headers={"content-type": "image/jpeg"}
                ).raise_for_status()
                time.sleep(0.2)
                s = state()
                p, m = s["pet"], s["mcu"]
                assert m["online"]
                if code == MULTIPLE:
                    assert p["event"] == init["pet"]["event"]
                elif p["event"] > init["pet"]["event"] and m["seq"] == p["event"] % 256:
                    if delay is None:
                        delay = round(time.monotonic() - t, 3)
                        assert p["pose"] == m["pose"] == pose
                        if duration:
                            assert p["duration"] == duration
                    assert p["event"] == init["pet"]["event"] + 1
            assert (code == MULTIPLE and p["card"] == "只展示一张卡") or delay is not None
            result = dict(
                code=code,
                kind=kind,
                pose=pose,
                focus=duration,
                latency=delay,
                events=p["event"] - init["pet"]["event"],
            )
            print(result, flush=True)
            records.append(result)
        after = state()
        assert after["pet"]["sessions"] == before["pet"]["sessions"]
        assert after["mcu"]["errors"] == before["mcu"]["errors"]
        return {
            "projected_cases": 96,
            "cases": records,
            "acks": after["mcu"]["acknowledgements"] - before["mcu"]["acknowledgements"],
            "errors": 0,
        }
    finally:
        for op in ("leave", "cancel"):
            api.post("/action", json={"action": op}).raise_for_status()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:17646")
    parser.add_argument("--board", type=Path, help="Run USB commissioning; write results here")
    args = parser.parse_args()
    scenes = generate()
    if args.board:
        with httpx.Client(base_url=args.base, timeout=5, trust_env=False) as client:
            result = verify(client, scenes)
        args.board.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")

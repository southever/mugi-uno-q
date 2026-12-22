"""Exercise the real UNO Q with a translated public hand photo, then disable vision and click."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

import cv2
import httpx
import numpy as np


def place(photo, target):
    # In the documented HaGRID fixture, landmark 9 is near pixel (585,188).
    assert photo.shape[:2] == (384, 683)
    x, y = target
    frame = np.full((360, 640, 3), 135, np.uint8)
    left = round(640 * (0.84 - 0.68 * x / 12)) - 105
    top = round(360 * (0.2 + 0.6 * y / 7)) - 97
    frame[top : top + 194, left : left + 203] = photo[91:285, 480:683]
    return cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 91])[1].tobytes()


def check(api, photo):
    def snapshot():
        return api.get("/state").raise_for_status().json()

    def act(op, data=None):
        return api.post("/action", json={"action": op, "value": data}).raise_for_status().json()

    before = snapshot()
    assert before["app"] == "mugi/1" and before["mcu"]["online"]
    assert before["pet"]["vision"] and not before["pet"]["focus"] and before["pet"]["game"] is None
    assert before["vision"]["camera"] is None and not before["vision"]["direct"]
    assert before["vision"]["engine"] == "ready"
    log = []
    start = time.monotonic()
    info = act("game")
    try:
        assert info["mcu"]["pose"] == "stars"
        for i in range(5):
            g = info["pet"]["game"]
            assert g["score"] == i
            target = g["target"]
            x, y = target
            assert int(info["mcu"]["pixels"][13 * y + x]) == info["pet"]["brightness"]
            img = place(photo, target)
            t = time.monotonic()
            cursor = None
            while time.monotonic() - t < 3.8:
                api.post(
                    "/frame", content=img, headers={"content-type": "image/jpeg"}
                ).raise_for_status()
                time.sleep(0.2)
                info = snapshot()
                assert info["mcu"]["online"]
                new = info["pet"]["game"]
                if new["cursor"]:
                    cursor = new["cursor"]
                if new["score"] > i and info["mcu"]["seq"] == info["pet"]["event"] % 256:
                    break
            log.append(
                dict(
                    target=target,
                    cursor=cursor,
                    score=new["score"],
                    elapsed=round(time.monotonic() - t, 3),
                )
            )
            print(log[-1], flush=True)
            assert new["score"] == i + 1 and cursor and new["target"] != target
        info = act("vision", False)
        assert info["vision"]["state"] == "off" and not info["pet"]["game"]["cursor"]
        assert (
            api.post("/frame", content=img, headers={"content-type": "image/jpeg"}).status_code
            == 409
        )
        g = info["pet"]["game"]
        old = [g["ticket"], *g["target"]]
        assert act("point", old)["pet"]["game"]["score"] == 6
        assert act("point", old)["pet"]["game"]["score"] == 6
        assert api.post("/action", json={"action": "focus", "value": 10}).status_code == 400
        assert (
            api.post(
                "/action", json={"action": "point", "value": [g["ticket"], 25, 30]}
            ).status_code
            == 400
        )
        act("vision", True)
        while time.monotonic() - start < 33:
            time.sleep(0.16)
            info = snapshot()
            if info["mcu"].get("pose") == "party":
                break
        p, m = info["pet"], info["mcu"]
        assert p["pose"] == m["pose"] == "party" and p["last_score"] == 6 and p["best"] >= 6
        assert p["game"] is None and m["errors"] == before["mcu"]["errors"]
        party_after = round(time.monotonic() - start, 2)
        host = (
            Path(__file__).resolve().parents[1]
            / ".local"
            / ("scenes.exe" if os.name == "nt" else "scenes")
        )
        raw = json.loads(subprocess.check_output([host]))[16][6]
        pixels = "".join(str((int(k) * p["brightness"] + 5) // 7) for k in raw[2:])
        time.sleep(2.15)
        assert snapshot()["mcu"]["pixels"] == pixels
        report = dict(
            synthetic_positions=log,
            click_without_vision=True,
            duplicate_ignored=True,
            invalid_rejected=True,
            focus_excluded=True,
            elapsed=party_after,
            digits_after=round(time.monotonic() - start, 2),
            result=p["last_score"],
            score_pixels_match=True,
            pose=m["pose"],
            acks=m["acknowledgements"] - before["mcu"]["acknowledgements"],
            errors=0,
        )
        return report
    finally:
        info = snapshot()
        if info["pet"]["game"]:
            act("leave")
        if not info["pet"]["vision"]:
            act("vision", True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("photo", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--base", default="http://127.0.0.1:17646")
    args = ap.parse_args()
    with httpx.Client(base_url=args.base, timeout=5, trust_env=False) as api:
        report = check(
            api, cv2.imdecode(np.frombuffer(args.photo.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
        )
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report["result"], report["pose"], report["elapsed"], flush=True)

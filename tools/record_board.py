"""Read a few seconds of real MCU display responses while tools/replay.py runs.

The file contains only timestamps, the MCU frame counter, two LED codes and
104 matrix levels per sample. There are no images, private IDs or user stats.
"""

import argparse
import json
import time
from pathlib import Path

import httpx
from replay import EXPECTED

POSES = ["idle", *EXPECTED.values()]


def capture(api, timeout):
    start = time.monotonic()
    frames = {}
    track = None
    first = 0
    block = []
    while time.monotonic() - start < timeout:
        s = api.get("/state").raise_for_status().json()
        p, m = s["pet"], s["mcu"]
        assert s["app"] == "mugi/1" and m["online"] and m["errors"] == 0
        pose = m["pose"]
        assert p["brightness"] == 5 and p["color"]
        if pose != p["pose"] or m["seq"] != p["event"] % 256:
            time.sleep(0.04)
            continue
        ticket = pose, p["event"]
        if ticket != track:
            if track and track[0] not in frames and len(block) >= 10 and block[-1][0] >= 1560:
                frames[track[0]] = block
                print(track[0], len(block), block[-1][0], flush=True)
                if len(frames) == len(POSES):
                    return {name: frames[name] for name in POSES}
            first = time.monotonic()
            block = []
            track = ticket
            if pose != "idle" and (
                p["age"] > 0.39 or p["source"] != "hand" or EXPECTED.get(p["gesture"]) != pose
            ):
                track = None
        elapsed = round(1000 * (time.monotonic() - first))
        if track and pose in POSES and pose not in frames and elapsed <= 4300:
            if not block or block[-1][1] != m["frame"]:
                raw = "".join(map(str, m["leds"])) + m["pixels"]
                assert len(raw) == 106 and raw.isdigit() and max(raw) <= "6"
                block.append([elapsed, m["frame"], raw])
        time.sleep(0.083)
    raise TimeoutError(list(set(POSES) - frames.keys()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("--base", default="http://127.0.0.1:17646")
    ap.add_argument("--timeout", type=float, default=460)
    args = ap.parse_args()
    with httpx.Client(base_url=args.base, timeout=4, trust_env=False) as api:
        samples = capture(api, args.timeout)
    lines = [
        json.dumps(name) + ":[\n" + ",\n".join(json.dumps(row) for row in rows) + "\n]"
        for name, rows in samples.items()
    ]
    args.output.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="ascii")

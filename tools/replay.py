"""Replay public fixture JPEGs over a USB forward. Do not run on a live camera session."""

import argparse
import json
import time
from pathlib import Path

import httpx

EXPECTED = {
    "palm": "wave",
    "fist": "curl",
    "thumb": "proud",
    "one": "chase",
    "two": "hop",
    "three": "fish",
    "ok": "bubble",
    "heart": "love",
}


def run(base, fixtures, out, rounds, hold, period=0.1, dim=False):
    images = {k: (fixtures / (k + ".jpg")).read_bytes() for k in [*EXPECTED, "blank", "face"]}
    if dim:
        import cv2
        import numpy as np

        # A deterministic low-exposure regression input, not a live camera trial.
        for name, data in images.items():
            raw = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
            images[name] = cv2.imencode(
                ".jpg", cv2.convertScaleAbs(raw, alpha=0.18), [cv2.IMWRITE_JPEG_QUALITY, 90]
            )[1].tobytes()
    passed = []
    with (
        httpx.Client(base_url=base, timeout=4, trust_env=False) as api,
        out.open("w", encoding="utf8") as file,
    ):

        def snapshot():
            return api.get("/state").raise_for_status().json()

        before = snapshot()
        assert before["app"] == "mugi/1" and before["mcu"]["online"]
        assert before["pet"]["vision"] and not before["pet"]["focus"]
        assert not before["vision"]["direct"] and before["vision"]["camera"] is None
        start = time.monotonic()

        def step(name, duration):
            t0 = time.monotonic()
            seen = snapshot()["pet"]["event"]
            events, poses, ms = [], set(), []
            frames = 0
            while time.monotonic() - t0 < duration:
                deadline = time.monotonic() + period
                api.post(
                    "/frame", content=images[name], headers={"content-type": "image/jpeg"}
                ).raise_for_status()
                current = snapshot()
                pet, mcu = current["pet"], current["mcu"]
                assert mcu["online"] and len(mcu["pixels"]) == 104
                poses.add(mcu["pose"])
                if pet["event"] != seen and mcu["seq"] == pet["event"] % 256:
                    seen = pet["event"]
                    events.append([pet["gesture"], mcu["pose"], round(time.monotonic() - t0, 3)])
                if current["vision"]["ms"]:
                    ms.append(current["vision"]["ms"])
                frames += 1
                time.sleep(max(0.0, deadline - time.monotonic()))
            ok = (
                (len(events) == 1 and events[0][:2] == [name, EXPECTED[name]])
                if name in EXPECTED
                else not events
            )
            if name == "face":
                ok = ok and "look" in poses
            if name == "blank" and duration >= 45:
                ok = ok and "sleep" in poses
            passed.append(ok)
            print(
                json.dumps(
                    dict(
                        t=round(time.monotonic() - start, 2),
                        name=name,
                        frames=frames,
                        seconds=duration,
                        poses=sorted(poses),
                        events=events,
                        ok=ok,
                        median_ms=sorted(ms)[len(ms) // 2] if ms else None,
                    )
                ),
                file=file,
                flush=True,
            )
            if not ok:
                print(name, events, "check", flush=True)

        step("blank", 49)
        step("face", 5)
        for n in range(rounds):
            for name in EXPECTED:
                step("blank", 1.85)
                step(name, hold)
            print("round", n + 1, "complete", flush=True)
        step("blank", 3.0)
        after = snapshot()
        print(
            json.dumps(
                dict(
                    elapsed=round(time.monotonic() - start, 2),
                    ack=after["mcu"]["acknowledgements"] - before["mcu"]["acknowledgements"],
                    errors=after["mcu"]["errors"] - before["mcu"]["errors"],
                    inputs=after["vision"]["received"] - before["vision"]["received"],
                    processed=after["vision"]["processed"] - before["vision"]["processed"],
                    period=period,
                    dim=dim,
                    passed=all(passed),
                )
            ),
            file=file,
        )
        if not all(passed) or after["mcu"]["errors"] != before["mcu"]["errors"]:
            raise SystemExit(2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("fixtures", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--base", default="http://127.0.0.1:17646")
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--hold", type=float, default=12.0)
    p.add_argument("--period", type=float, default=0.1)
    p.add_argument("--dim", action="store_true")
    args = p.parse_args()
    run(args.base, args.fixtures, args.output, args.rounds, args.hold, args.period, args.dim)

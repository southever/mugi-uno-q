"""Independent snapshot test on UNO Q. No web connection or user camera is used.

Prepare a public-photo test archive on the host. 'run' and 'summary' also work
inside an offline ARM64 container. The cropped view uses an annotated box and
is only a diagnostic of the effect of hand size.
"""

import argparse
import json
import statistics
import time
import zipfile
from collections import Counter
from pathlib import Path

LABELS = {
    "palm": "palm",
    "stop": "palm",
    "stop_inverted": "palm",
    "like": "thumb",
    "one": "one",
    "fist": "fist",
    "ok": "ok",
    "three": "three",
    "three2": "three",
    "peace": "two",
    "peace_inverted": "two",
    "two_up": "two",
    "two_up_inverted": "two",
}
GROUPS = ("palm", "fist", "thumb", "one", "two", "three", "ok", "other")


def prepare(root, initial, output):
    docs = json.loads((root / "labels.json").read_bytes())
    sources = sorted(f for f in root.glob("*/*.jpg") if f.stem in docs)
    # ZIP entry order differs from lexical file order. Use the actual earlier IDs.
    earlier = json.loads((initial / "labels.json").read_bytes())
    visited = {row["user_id"] for row in earlier.values()}
    assert len(earlier) == 1548 and set(earlier).issubset(docs)
    training = {item["user_id"] for item in docs.values() if int(item["user_id"][:8], 16) % 3}
    test = set()
    samples = []
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as z:
        for f in sources:
            d = docs[f.stem]
            uid = d["user_id"]
            if uid in visited or uid in training:
                continue
            test.add(uid)
            rect = d["bboxes"][d["labels"].index(f.parent.name)]
            z.write(f, str(len(samples)) + ".jpg")
            samples.append([LABELS.get(f.parent.name, "other"), rect])
        assert not test.intersection(visited | training) and len(test) > 0
        index = dict(samples=samples, test_subjects=len(test), development_subjects=len(training))
        z.writestr("index.json", json.dumps(index))
    print(
        len(training),
        "development subjects,",
        len(test),
        "test subjects,",
        len(samples),
        "test frames",
    )


def run(archive, model, out):
    import cv2
    import mediapipe as mp
    import numpy as np
    from gestures import Classifier
    from light import balance
    from mediapipe.tasks.python import BaseOptions, vision

    cv2.setNumThreads(1)
    clf = Classifier()
    config = vision.GestureRecognizerOptions(
        base_options=BaseOptions(model_asset_path=str(model)),
        num_hands=1,
        min_hand_detection_confidence=0.48,
        min_hand_presence_confidence=0.48,
        running_mode=vision.RunningMode.IMAGE,
    )
    with (
        zipfile.ZipFile(archive) as z,
        out.open("w") as stream,
        vision.GestureRecognizer.create_from_options(config) as task,
    ):
        index = json.loads(z.read("index.json"))
        samples = index.pop("samples")
        print(
            json.dumps({**index, "n": len(samples), "mp": mp.__version__, "cv2": cv2.__version__}),
            file=stream,
            flush=True,
        )
        for crop in (0, 1) if index.get("boxes", True) else (0,):
            begin = time.monotonic()
            for i, (label, rect) in enumerate(samples):
                img = cv2.imdecode(np.frombuffer(z.read(f"{i}.jpg"), np.uint8), cv2.IMREAD_COLOR)
                h, w = img.shape[:2]
                if crop:
                    x, y, ww, hh = np.array(rect) * [w, h, w, h]
                    radius = max(ww, hh) * 1.35
                    cx, cy = x + ww / 2, y + hh / 2
                    img = img[
                        max(0, int(cy - radius)) : int(cy + radius),
                        max(0, int(cx - radius)) : int(cx + radius),
                    ]
                    img = cv2.resize(img, None, fx=380 / img.shape[1], fy=380 / img.shape[1])
                    h, w = img.shape[:2]
                if max(h, w) > 640:
                    img = cv2.resize(
                        img,
                        (round(640 * w / max(h, w)), round(640 * h / max(h, w))),
                        interpolation=cv2.INTER_AREA,
                    )
                    h, w = img.shape[:2]
                img, gain = balance(img)
                result = None
                start = time.monotonic()
                if img is not None:
                    result = task.recognize(
                        mp.Image(
                            image_format=mp.ImageFormat.SRGB,
                            data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB),
                        )
                    )
                predicted = None
                detected = bool(result and result.hand_landmarks)
                if detected:
                    head = result.gestures[0][0]
                    points = [[p.x, p.y, p.z] for p in result.hand_landmarks[0]]
                    predicted, _ = clf.predict(points, w, h, head.category_name, head.score)
                ms = round(1000 * (time.monotonic() - start), 1)
                print(
                    json.dumps([crop, i, label, predicted, detected, ms]), file=stream, flush=True
                )
                if (i + 1) % 100 == 0:
                    print(crop, i + 1, round(time.monotonic() - begin, 2), flush=True)
    print(json.dumps(summarize(out)), flush=True)


def summarize(out):
    meta, *lines = [json.loads(s) for s in out.read_text().splitlines()]
    report = {"meta": meta}
    views = ("original", "annotated_crop") if meta.get("boxes", True) else ("original",)
    for crop, kind in enumerate(views):
        rows = [row for row in lines if row[0] == crop]
        assert len(rows) == meta["n"] == len({r[1] for r in rows})
        result = {}
        for label in meta.get("groups", GROUPS):
            group = [r for r in rows if r[2] == label]
            result[label] = dict(
                rows=len(group),
                missed_hand=sum(not r[4] for r in group),
                abstained=sum(r[4] and not r[3] for r in group),
                predictions=dict(Counter(r[3] for r in group if r[3])),
            )
        targets = [r for r in rows if r[2] != "other"]
        report[kind] = dict(
            targets=len(targets),
            correct=sum(r[3] == r[2] for r in targets),
            wrong=sum(r[3] is not None and r[3] != r[2] for r in targets),
            unrecognized=sum(r[3] is None for r in targets),
            distractors=len(rows) - len(targets),
            false_responses=sum(r[2] == "other" and r[3] is not None for r in rows),
            median_inference_ms=statistics.median(r[5] for r in rows),
            classes=result,
        )
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="op", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("data", type=Path)
    p.add_argument("initial", type=Path)
    p.add_argument("out", type=Path)
    p = sub.add_parser("run")
    p.add_argument("archive", type=Path)
    p.add_argument("model", type=Path)
    p.add_argument("out", type=Path)
    p = sub.add_parser("summary")
    p.add_argument("out", type=Path)
    args = ap.parse_args()
    if args.op == "prepare":
        prepare(args.data, args.initial, args.out)
    elif args.op == "run":
        run(args.archive, args.model, args.out)
    else:
        print(json.dumps(summarize(args.out), indent=2))

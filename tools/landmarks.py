"""Extract independent MediaPipe Lite landmark predictions for public HaGRID samples."""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision


def view(image, rect, crop):
    if not crop:
        return image
    h, w = image.shape[:2]
    x, y, ww, hh = np.array(rect) * [w, h, w, h]
    r = max(ww, hh) * 1.35
    cx = x + ww / 2
    cy = y + hh / 2
    image = image[max(0, int(cy - r)) : int(cy + r), max(0, int(cx - r)) : int(cx + r)]
    return cv2.resize(image, None, fx=380 / image.shape[1], fy=380 / image.shape[1])


def extract(root, model, dest, workers):
    start = time.monotonic()
    cv2.setNumThreads(1)
    ann = json.loads((root / "labels.json").read_bytes())
    sources = sorted(f for f in root.glob("*/*.jpg") if f.stem in ann)
    assert len(sources) == len(ann)

    def unit(group):
        result = []
        options = vision.GestureRecognizerOptions(
            base_options=BaseOptions(model_asset_buffer=model.read_bytes()),
            min_hand_detection_confidence=0.48,
            min_hand_presence_confidence=0.48,
            num_hands=1,
        )
        with vision.GestureRecognizer.create_from_options(options) as recognizer:
            for index, f in enumerate(sources[group::workers]):
                data = ann[f.stem]
                lab = f.parent.name
                rect = data["bboxes"][data["labels"].index(lab)]
                original = cv2.imdecode(np.frombuffer(f.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
                for crop in (0, 1):
                    im = view(original, rect, crop)
                    frame = mp.Image(
                        image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
                    )
                    pred = recognizer.recognize(frame)
                    top = pred.gestures[0][0] if pred.gestures else None
                    points = (
                        [
                            [round(i.x, 5), round(i.y, 5), round(i.z, 5)]
                            for i in pred.hand_landmarks[0]
                        ]
                        if top
                        else []
                    )
                    result.append(
                        dict(
                            label=lab,
                            test=int(data["user_id"][:8], 16) % 3 == 0,
                            id=f.stem,
                            hand=data["leading_hand"],
                            w=im.shape[1],
                            h=im.shape[0],
                            box=rect,
                            raw=top.category_name if top else "-",
                            score=round(top.score, 4) if top else 0,
                            points=points,
                            crop=crop,
                        )
                    )
                if (index + 1) % 250 == 0 and not group:
                    print(
                        "images",
                        workers * (index + 1),
                        "elapsed",
                        round(time.monotonic() - start, 1),
                        flush=True,
                    )
        return result

    with ThreadPoolExecutor(workers) as pool:
        rows = [v for group in pool.map(unit, range(workers)) for v in group]
    rows.sort(key=lambda r: (r["crop"], r["label"], r["id"]))
    dest.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf8")
    print(len(rows), "views", round(time.monotonic() - start, 1), "seconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("model", type=Path, help="hands.task from the active runtime on UNO Q")
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    extract(args.data, args.model, args.output, args.workers)

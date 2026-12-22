"""Fit a small linear model on HaGRID hand landmarks, never on user camera data."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pet/python"))
from gestures import features, normalized  # noqa: E402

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


def train(inputs, output):
    x, y = [], []
    for path in inputs:
        for row in json.loads(path.read_bytes()):
            if row["test"] or not row["points"]:
                continue
            pts = normalized(row["points"], row["w"], row["h"])
            if pts is None:
                continue
            x.append(features(pts, row["raw"], row["score"]))
            y.append(LABELS.get(row["label"], "other"))
    scaler = StandardScaler().fit(x)
    model = LogisticRegression(
        alpha=1 / 0.22, max_iter=1000, class_weight="balanced", random_state=0
    )
    model.fit(scaler.transform(x), y)
    # Fold feature standardization into a matrix product. No pickle or sklearn on board.
    weight = model.coef_ / scaler.scale_
    np.savez_compressed(
        output,
        weight=weight.astype("float32"),
        bias=(model.intercept_ - weight @ scaler.mean_).astype("float32"),
        names=model.classes_,
    )
    print(len(x), "training observations", weight.shape)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "pet/python/gesture_weights.npz")
    args = parser.parse_args()
    train(args.inputs, args.output)

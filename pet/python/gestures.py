"""Single-hand classifier. Geometry is independent of pixel size and handedness."""

from pathlib import Path

import numpy as np

TIPS = np.array([4, 8, 12, 16, 20])
FINGERS = np.arange(1, 21).reshape(5, 4)
RAW = ("Open_Palm", "Closed_Fist", "Thumb_Up", "Thumb_Down", "Pointing_Up", "Victory", "ILoveYou")
PAIRS = np.triu_indices(5, 1)
THRESHOLD = 0.78


def normalized(points, width, height):
    p = np.asarray(points, dtype=np.float64) * [width, height, width]
    if p.shape != (21, 3) or not np.isfinite(p).all():
        return None
    p -= p[0].copy()
    scale = np.linalg.norm(p[9])
    if scale < min(width, height) * 0.045:
        return None
    return p / scale


def features(p, raw, score):
    """Finger extension, inter-tip distances, thumb reach, direction, MP priors."""
    tips = p[TIPS]
    fingers = p[FINGERS]
    wrist = np.linalg.norm(tips, axis=1)
    ratio = wrist / np.maximum(0.05, np.linalg.norm(p[TIPS - 2], axis=1))
    length = np.linalg.norm(np.diff(fingers, axis=1), axis=2).sum(axis=1)
    straight = np.linalg.norm(tips - fingers[:, 0], axis=1) / np.maximum(0.05, length)
    pairs = np.linalg.norm(tips[:, None] - tips[None, :], axis=2)[PAIRS]
    thumb = np.linalg.norm(p[[5, 6, 9, 10, 13, 17]] - p[4], axis=1)
    prior = [score if raw == tag else 0.0 for tag in RAW]
    # Relative fingertip position disambiguates shushing, pointing and the OK sign.
    return np.concatenate(
        [
            wrist,
            ratio,
            straight,
            pairs,
            thumb,
            -tips[:, 1],
            tips[:, 2],
            p[9, 1:3],
            prior,
            np.abs(tips[:, 0]),
            np.linalg.norm(tips[:, :2] - p[4, :2], axis=1)[1:],
            p[TIPS - 1, 1],
            np.linalg.norm(p[TIPS] - p[TIPS - 2], axis=1),
            [np.linalg.norm(p[17] - p[5]), p[6, 1] - p[4, 1]],
        ]
    )


def heart(p, raw, score):
    # The explicit ILY gesture is an alternative when the crossed tips occlude.
    reach = np.linalg.norm(p[TIPS], axis=1)
    extension = reach / np.maximum(0.05, np.linalg.norm(p[TIPS - 2], axis=1))
    if (
        raw == "ILoveYou"
        and score >= 0.56
        and extension[1] > 1.1
        and extension[4] > 1.1
        and reach[0] > 1.25
    ):
        return True
    # Korean finger heart. Pinch above three curled fingers, away from the palm.
    gap = np.linalg.norm(p[4, :2] - p[8, :2])
    close = gap < 0.34
    crossed = (
        gap < 0.66
        and np.linalg.norm(p[4, :2] - p[7, :2]) < 0.49
        and np.linalg.norm(p[3, :2] - p[7, :2]) < 0.59
        and reach[1] - reach[2] > 0.32
    )
    return (
        (close or crossed)
        and np.max(extension[2:]) < 1.04
        and reach[1] > 1.25
        and reach[0] > 1.20
        and p[10, 1] - max(p[8, 1], p[4, 1]) > 0.06
        and p[4, 1] < p[2, 1] - 0.22
    )


class Classifier:
    def __init__(self, path=Path(__file__).with_name("gesture_weights.npz")):
        with np.load(path, allow_pickle=False) as params:
            self.names = params["names"].tolist()
            self.weight = params["weight"]
            self.bias = params["bias"]

    def predict(self, points, w, h, raw, score):
        p = normalized(points, w, h)
        if p is None:
            return None, 0.0
        if heart(p, raw, score):
            return "heart", None  # a geometric rule has no probability score
        logits = self.weight @ features(p, raw, score) + self.bias
        scores = np.exp(logits - logits.max())
        scores /= scores.sum()
        best = int(scores.argmax())
        name = self.names[best]
        quality = float(scores[best])
        if name == "other" or quality < THRESHOLD:
            return None, quality
        # Suppress a folded thumb and a sideways or downward thumb.
        if name == "thumb" and p[6, 1] - p[4, 1] < 0.30:
            return None, quality
        if name == "ok" and np.linalg.norm(p[4, :2] - p[8, :2]) > 0.46:
            return None, quality
        return name, quality

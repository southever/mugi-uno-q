"""Lift dim but structured scenes and reject black/uniform frames before inference."""

import cv2
import numpy as np


def balance(img):
    small = cv2.cvtColor(
        cv2.resize(img, (32, 24), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY
    )
    mean = small.mean()
    if mean < 10 and small.std() < 6:
        return None, 1.0
    if mean >= 65:
        return img, 1.0
    # Use the bright end of the distribution to protect highlights and prevent
    # a light background from triggering a big gain while a hand enters the frame.
    limit = int(np.partition(small.ravel(), 752)[752])
    gain = round(min(4.5, 82 / max(1.0, mean), 206 / max(1, limit)), 1)
    if gain <= 1.2:
        return img, 1.0
    return cv2.convertScaleAbs(img, alpha=gain), float(gain)

"""Private vision subprocess. Framed JPEG in, one small JSON observation out."""

import json
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from cards import CardReader
from gestures import Classifier
from light import balance
from mediapipe.tasks.python import BaseOptions, vision

ROOT = Path(__file__).resolve().parents[1]
MAX_FRAME = 384 * 1024


class Tracker:
    def __init__(self, model):
        cv2.setNumThreads(1)
        self.classifier = Classifier()
        self.cards = CardReader()
        self.hand = vision.GestureRecognizer.create_from_options(
            vision.GestureRecognizerOptions(
                base_options=BaseOptions(model_asset_path=str(model)),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=1,
                min_hand_detection_confidence=0.48,
                min_hand_presence_confidence=0.48,
                min_tracking_confidence=0.5,
            )
        )
        face_model = ROOT / "assets" / "models" / "blaze_face_short_range.tflite"
        self.face = vision.FaceDetector.create_from_options(
            vision.FaceDetectorOptions(
                base_options=BaseOptions(model_asset_path=str(face_model)),
                min_detection_confidence=0.62,
            )
        )
        self.last_ms = -1
        self.next_face = 0.0

    def close(self):
        self.hand.close()
        self.face.close()

    def infer(self, data):
        start = time.monotonic()
        img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return {"error": "decode"}
        h, w = img.shape[:2]
        if max(h, w) > 640:
            img = cv2.resize(
                img,
                (max(1, round(640 * w / max(h, w))), max(1, round(640 * h / max(h, w)))),
                interpolation=cv2.INTER_AREA,
            )
            h, w = img.shape[:2]
        img, gain = balance(img)
        if img is None:
            return {"dark": True, "hand": False, "face": False}
        code = self.cards.read(img)
        if code is not None:
            return {
                "card": code,
                "hand": False,
                "face": False,
                "gain": gain,
                "ms": round((time.monotonic() - start) * 1000, 1),
            }
        rgb = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        self.last_ms = max(self.last_ms + 1, int(start * 1000))
        result = self.hand.recognize_for_video(rgb, self.last_ms)
        observation = {"hand": bool(result.hand_landmarks), "gain": gain}
        if result.hand_landmarks:
            pts = [[p.x, p.y, p.z] for p in result.hand_landmarks[0]]
            raw = result.gestures[0][0]
            key, confidence = self.classifier.predict(pts, w, h, raw.category_name, raw.score)
            # Keep the gaze free to follow a moving finger while the action is latched.
            x, y = pts[8 if key == "one" else 9][:2]
            observation.update(
                gesture=key,
                confidence=round(confidence, 3) if confidence is not None else None,
                gaze=[round(1 - x, 3), round(y, 3)],
                palm=[round(1 - pts[9][0], 3), round(pts[9][1], 3)],
            )
        elif start >= self.next_face:
            self.next_face = start + 0.62
            found = self.face.detect(rgb).detections
            observation["face"] = bool(found)
            if found:
                box = max((d.bounding_box for d in found), key=lambda b: b.width * b.height)
                observation["gaze"] = [
                    round(1 - (box.origin_x + box.width * 0.5) / w, 3),
                    round((box.origin_y + box.height * 0.5) / h, 3),
                ]
        observation["ms"] = round((time.monotonic() - start) * 1000, 1)
        return observation


def run(model):
    tracker = Tracker(model)
    print('{"ready":true}', flush=True)
    try:
        while size := sys.stdin.buffer.read(4):
            length = int.from_bytes(size, "big")
            if len(size) != 4 or length < 4 or length > MAX_FRAME:
                break
            frame = sys.stdin.buffer.read(length)
            if len(frame) < length:
                break
            try:
                response = tracker.infer(frame)
            except (cv2.error, ValueError, RuntimeError, IndexError):
                response = {"error": "inference"}
            print(json.dumps(response, separators=(",", ":")), flush=True)
            del frame
    finally:
        tracker.close()


if __name__ == "__main__":
    run(sys.argv[1])

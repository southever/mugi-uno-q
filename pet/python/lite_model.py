"""Keep the full palm detector and attach the official Lite landmark regressor.

The original metadata defines input normalization and the ordering of the
outputs. The lighter detectors in the Solutions package need it for Tasks.
No weights are edited. Runs once, before the vision worker starts.
"""

import io
import sys
import zipfile
from pathlib import Path

import mediapipe as mp
from mediapipe.tasks.python.metadata.metadata import MetadataDisplayer, MetadataPopulator


def bundle(items):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as dst:
        for name, blob in items.items():
            dst.writestr(zipfile.ZipInfo(name), blob)
    return stream.getvalue()


def with_metadata(original, lite):
    reader = MetadataDisplayer.with_model_buffer(original)
    writer = MetadataPopulator.with_model_buffer(lite.read_bytes())
    writer.load_metadata_buffer(reader.get_metadata_buffer())
    writer.load_associated_file_buffers(
        {
            f: reader.get_associated_file_buffer(f)
            for f in reader.get_packed_associated_file_list()
            if f not in writer.get_packed_associated_file_list()
        }
    )
    writer.populate()
    return writer.get_model_buffer()


def build(model, path):
    base = Path(mp.__file__).parent / "modules"
    weights = base / "hand_landmark/hand_landmark_lite.tflite"
    with zipfile.ZipFile(model) as source:
        with zipfile.ZipFile(io.BytesIO(source.read("hand_landmarker.task"))) as hand:
            detector = bundle(
                {
                    "hand_detector.tflite": hand.read("hand_detector.tflite"),
                    "hand_landmarks_detector.tflite": with_metadata(
                        hand.read("hand_landmarks_detector.tflite"), weights
                    ),
                }
            )
        Path(path).write_bytes(
            bundle(
                {
                    "hand_landmarker.task": detector,
                    "hand_gesture_recognizer.task": source.read("hand_gesture_recognizer.task"),
                }
            )
        )


if __name__ == "__main__":
    build(*sys.argv[1:])

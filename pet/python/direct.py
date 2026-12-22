"""Read one external UVC camera on Linux. Terminating this worker releases its fd."""

import sys
import time
from pathlib import Path


def find_camera(root=Path("/sys/class/video4linux"), dev=Path("/dev")):
    for node in sorted(root.glob("video*")):
        try:
            # The UNO Q also exposes two Qualcomm codecs as /dev/video*.
            if (node / "index").read_text().strip() != "0":
                continue
            name = (node / "name").read_text().strip().lower()
            device = (node / "device").resolve(strict=True)
            ids = [p for p in device.parents if (p / "idVendor").exists()]
            if not ids:
                continue
            vendor = (ids[0] / "idVendor").read_text().strip().lower()
            product = (ids[0] / "idProduct").read_text().strip().lower()
            if (vendor, product) == ("32e6", "9221") or "ff-camera" in name:
                return dev / node.name
        except OSError:
            continue
    return None


def stream(path):
    import cv2

    cv2.setNumThreads(1)
    cap = cv2.VideoCapture(str(path), cv2.CAP_V4L2)
    try:
        if not cap.isOpened():
            raise RuntimeError("UVC open failed")
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        # The FF-Camera's 30 fps MJPEG mode blacks out under weak light.
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"YUYV"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 10)
        next_frame = 0.0
        while cap.grab():
            now = time.monotonic()
            if now < next_frame:
                continue
            next_frame = now + 0.061
            good, img = cap.retrieve()
            if not good:
                break
            height, width = img.shape[:2]
            if width > 640:
                img = cv2.resize(
                    img, (640, round(640 * height / width)), interpolation=cv2.INTER_AREA
                )
            good, jpeg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 84])
            if good:
                sys.stdout.buffer.write(jpeg.nbytes.to_bytes(4, "big"))
                sys.stdout.buffer.write(jpeg.tobytes())
                sys.stdout.buffer.flush()
    finally:
        cap.release()


if __name__ == "__main__":
    stream(sys.argv[1])

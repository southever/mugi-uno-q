"""Convert the named external camera to JPEG. All recognition stays on UNO Q."""

import base64
import subprocess
import threading
import time

from board import NO_WINDOW, ROOT, BoardError

CAMERA = "FF-Camera"


def ffmpeg():
    path = ROOT / "capture/ffmpeg.exe"
    if path.is_file():
        return str(path)
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def images(stream):
    """Split the MJPEG byte stream without decoding it or buffering old frames."""
    buf = bytearray()
    while chunk := stream.read1(65536):
        buf.extend(chunk)
        while True:
            start = buf.find(b"\xff\xd8")
            if start < 0:
                if len(buf) > 1:
                    del buf[:-1]
                break
            end = buf.find(b"\xff\xd9", start + 2)
            if end < 0:
                if len(buf) > 384 * 1024:
                    buf.clear()
                break
            image = bytes(buf[start : end + 2])
            del buf[: end + 2]
            if 4 <= len(image) <= 384 * 1024:
                yield image


class Relay:
    def __init__(self, link):
        self.link = link
        self.proc = None
        self.lock = threading.RLock()
        self.enabled = threading.Event()
        self.closed = threading.Event()
        self.last = 0.0
        self.period = 0.078
        self.frame = None
        self.state = "off"
        self.retry = 0.0
        self.reader = threading.Thread(target=self.capture, daemon=True)
        self.sender = threading.Thread(target=self.pump, daemon=True)

    def start(self):
        self.reader.start()
        self.sender.start()

    def toggle(self, active):
        with self.lock:
            if active:
                self.enabled.set()
                return
            self.enabled.clear()
            self.frame = None
            self.last = 0.0
            if self.proc and self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=2)
            self.state = "off"
            self.retry = 0.0

    def close(self):
        self.closed.set()
        self.toggle(False)
        for thread in (self.reader, self.sender):
            if thread.is_alive():
                thread.join(timeout=3)

    def capture(self):
        while not self.closed.is_set():
            if not self.enabled.wait(0.2) or self.closed.is_set():
                continue
            if self.retry > time.monotonic():
                self.closed.wait(0.25)
                continue
            proc = None
            try:
                with self.lock:
                    if not self.enabled.is_set():
                        continue
                    self.state = "opening"
                    self.last = time.monotonic()
                    proc = self.proc = subprocess.Popen(
                        [
                            ffmpeg(),
                            "-nostdin",
                            "-loglevel",
                            "error",
                            "-f",
                            "dshow",
                            "-video_size",
                            "1280x720",
                            "-framerate",
                            "10",
                            "-pixel_format",
                            "yuyv422",
                            "-i",
                            "video=" + CAMERA,
                            "-an",
                            "-vf",
                            "scale=640:360:flags=area,format=yuvj420p",
                            "-c:v",
                            "mjpeg",
                            "-q:v",
                            "3",
                            "-threads",
                            "2",
                            "-f",
                            "mjpeg",
                            "pipe:1",
                        ],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        creationflags=NO_WINDOW,
                    )
                for data in images(proc.stdout):
                    with self.lock:
                        if not self.enabled.is_set() or proc.poll() is not None:
                            break
                        self.last = time.monotonic()
                        self.frame = data
                        self.state = "open"
            except (OSError, RuntimeError):
                pass
            finally:
                with self.lock:
                    if proc:
                        if proc.poll() is None:
                            proc.kill()
                        proc.wait(timeout=2)
                        proc.stdout.close()
                    self.proc = self.frame = None
                    if self.enabled.is_set():
                        self.state = "missing"
                        self.retry = time.monotonic() + 3.0

    def pump(self):
        sent = 0.0
        while not self.closed.is_set():
            if not self.enabled.wait(0.2):
                continue
            now = time.monotonic()
            with self.lock:
                if self.proc and now - self.last > 5.0 and self.proc.poll() is None:
                    self.proc.kill()
                jpeg, tick = self.frame, self.last
            if jpeg and tick != sent and now - tick < 0.45:
                try:
                    self.link.request("POST", "/frame", jpeg)
                    sent = tick
                except BoardError:
                    self.closed.wait(0.18)
            del jpeg
            self.closed.wait(self.period)

    def preview(self):
        with self.lock:
            if self.frame and self.enabled.is_set() and time.monotonic() - self.last < 0.5:
                return "data:image/jpeg;base64," + base64.b64encode(self.frame).decode("ascii")
        return None

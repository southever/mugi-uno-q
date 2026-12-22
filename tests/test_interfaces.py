import asyncio
import io
import time

import board
import numpy as np
import pytest
from camera import MAX_FRAME, Camera
from companion import Companion
from direct import find_camera
from gestures import Classifier, features, normalized
from light import balance
from matrix import Matrix
from relay import Relay, images

FRAME = b"\xff\xd8one\xff\xd9"


def test_backlight_and_darkness():
    dark = np.zeros((90, 160, 3), np.uint8)
    assert balance(dark)[0] is None
    dim = dark + 8
    dim[30:50, 20:100] = 45
    out, gain = balance(dim)
    assert 1.2 < gain <= 4.5 and out.mean() > dim.mean() and out.max() < 255
    light = dark + 124
    assert balance(light)[0] is light


def test_mcu_checks_and_timeout():
    pet = Companion(0)
    pet.command("hop", None, time.monotonic())

    def mock(name, packet, timeout):
        assert name == "mugi.sync" and timeout == 0.6
        return packet[:3] + bytes([5, 6, 0x23, 0x01]) + bytes([5] * 104)

    async def scenario():
        mcu = Matrix(pet, mock)
        assert await mcu.sync()
        data = mcu.status(time.monotonic())
        assert data["pose"] == "hop" and data["seq"] == 1 and data["leds"] == [5, 6]
        assert data["frame"] == 291 and data["pixels"] == "5" * 104
        assert not mcu.status(mcu.last_ack + 1.4)["online"]
        for response in (
            b"",
            b"\0" * 111,
            bytes([1, 7, 1, 8, 0]) + bytes(106),
            bytes([1, 7, 1]) + bytes(107) + bytes([6]),
            None,
        ):
            mcu.call = lambda *a, **k: response
            assert not await mcu.sync()
            data = mcu.status(time.monotonic())
            assert not data["online"] and "pixels" not in data
        assert data["errors"] == 5
        mcu.call = mock
        assert await mcu.sync()
        assert mcu.status(time.monotonic())["online"]

    asyncio.run(scenario())


def test_mailbox_and_status():
    pet = Companion(0)
    src = Camera(pet)
    src.engine = "loading"
    assert src.status(0)["state"] == "missing"
    for bad in (b"", b"jpeg", FRAME[:-1], FRAME + b"\0", b"x" * MAX_FRAME):
        assert not src.push(bad, "usb", 0.3)
    assert src.push(FRAME, "usb", 2)
    assert src.status(2.1)["state"] == "loading"
    assert src.push(b"\xff\xd8two\xff\xd9", "usb", 2.2)
    assert src.dropped == 1 and src.latest[1][2:5] == b"two"
    src.engine = "ready"
    src.last_out = 2.2
    assert src.status(2.4)["state"] == "live"
    src.dark = True
    assert src.status(2.5)["state"] == "dark"
    assert src.status(4.2)["state"] == "missing"
    src.direct = "/dev/video2"
    assert not src.push(FRAME, "usb", 5.1)
    assert src.push(FRAME, "direct", 5.2)
    assert not src.dark and src.status(5.3)["camera"] == "direct"
    src.last_out = 2.2
    assert src.status(5.3)["state"] == "stalled"
    pet.command("vision", False, 6)
    asyncio.run(src.stop())
    assert not src.push(FRAME, "direct", 6.5)
    assert src.status(7)["state"] == "off" and not src.latest and not src.source
    assert src.engine == "off" and not src.available.is_set()


def test_cancel_workers(monkeypatch):
    async def worker(self):
        await asyncio.Event().wait()

    monkeypatch.setattr(Camera, "detect", worker)
    monkeypatch.setattr(Camera, "capture", worker)

    async def scenario():
        pet = Companion(0)
        src = Camera(pet)
        await src.start()
        tasks = list(src.jobs)
        await src.start()
        assert len(tasks) == 2 and tasks == src.jobs
        await asyncio.sleep(0)
        await asyncio.wait_for(src.stop(), 1)
        assert not src.jobs and all(j.cancelled() for j in tasks)
        pet.command("vision", False, 1)
        await src.start()
        assert not src.jobs

    asyncio.run(scenario())


def test_usb_priority(tmp_path):
    root = tmp_path / "sys"
    dev = tmp_path / "dev"

    # A synthetic sysfs tree. The path of every USB interface has an idVendor ancestor.
    def video(k, name, vid="32e6", pid="9221", index=0):
        path = root / ("video" + str(k))
        path.mkdir(parents=True)
        (path / "device").mkdir()
        (path / "name").write_text(name)
        (path / "index").write_text(str(index))
        if vid:
            (path / "idVendor").write_text(vid)
            (path / "idProduct").write_text(pid)

    video(0, "qcom-venus", None)
    video(1, "Integrated Webcam", "1111", "2222")
    video(2, "FF-Camera", index=1)
    assert find_camera(root, dev) is None
    video(3, "USB Camera")
    assert find_camera(root, dev) == dev / "video3"


def test_usb_identity(monkeypatch):
    queried = []

    def fake(*args):
        if args == ("devices",):
            return "List of devices attached\nphone\tdevice\nboard\tdevice\nnot_ours\toffline"
        queried.append(args[1])
        return "Arduino SA,Imola\x00"

    monkeypatch.setattr(board, "adb", fake)
    monkeypatch.setattr(board, "candidates", lambda: {"board"})
    assert board.identify() == "board" and queried == ["board"]
    monkeypatch.setattr(board, "candidates", lambda: set())
    with pytest.raises(board.BoardError):
        board.identify()
    assert queried == ["board"]


def test_chunk_boundaries():
    class Stream(io.BytesIO):
        def read1(self, n):
            return self.read(min(n, 2))

    data = b"garbage" + FRAME + FRAME + b"\xff\xd8lost"
    assert list(images(Stream(data))) == [FRAME, FRAME]
    assert list(images(io.BytesIO(b"\xff\xd8" + b"." * 500000 + b"\xff\xd9" + FRAME))) == [FRAME]


def test_relay_forgets_on_stop():
    r = Relay(None)
    r.toggle(True)
    r.frame = FRAME
    r.last = time.monotonic()
    assert r.preview().startswith("data:image/jpeg;")
    r.toggle(False)
    assert not r.preview() and not r.enabled.is_set() and r.frame is None
    r.close()


def test_weight_contract_and_bad_landmarks():
    clf = Classifier()
    assert normalized(np.zeros((21, 3)), 640, 480) is None
    assert normalized(np.full((21, 3), np.nan), 640, 480) is None
    pts = np.arange(63).reshape(21, 3) * 0.01
    n = normalized(pts, 640, 480)
    flipped = normalized(pts * [-1, 1, 1], 640, 480)
    assert len(clf.names) == 8 and clf.weight.shape == (8, 50)
    np.testing.assert_allclose(features(n, "None", 0.7), features(flipped, "None", 0.7))
    assert clf.predict(np.zeros((21, 3)), 640, 480, "Open_Palm", 0.99) == (None, 0)

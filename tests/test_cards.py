import cv2
import numpy as np
import pytest
from cards import CARDS, MULTIPLE, CardGate, CardReader, dictionary
from companion import Companion
from light import balance


def marker(code, size=147):
    return cv2.aruco.generateImageMarker(dictionary(), code, size)


@pytest.mark.parametrize("code", CARDS)
def test_rotate_perspective_and_low_light(code):
    reader = CardReader()
    for k in range(4):
        raw = np.rot90(marker(code), k)
        border = cv2.copyMakeBorder(raw, 28, 28, 28, 28, cv2.BORDER_CONSTANT, value=255)
        src = np.float32([[0, 0], [202, 0], [202, 202], [0, 202]])
        dst = np.float32([[206, 39], [390, 83], [411, 261], [224, 278]])
        frame = cv2.warpPerspective(
            border, cv2.getPerspectiveTransform(src, dst), (640, 360), borderValue=125
        )
        dim = cv2.GaussianBlur(cv2.convertScaleAbs(frame, alpha=0.18), (5, 5), 1)
        color, _ = balance(cv2.cvtColor(dim, cv2.COLOR_GRAY2BGR))
        assert reader.read(color) == code


def test_unlisted_occluded_tiny_and_two_cards():
    reader = CardReader()
    image = np.full((360, 640), 255, np.uint8)
    image[84:231, 38:185] = marker(36)
    assert reader.read(image) is None
    image[84:231, 38:185] = marker(7)
    image[100:173, 40:144] = 175
    assert reader.read(image) is None
    image[:] = 255
    image[40:75, 40:75] = marker(7, 35)
    assert reader.read(image) is None
    image[84:231, 38:185] = marker(7)
    image[84:231, 310:457] = marker(28)
    assert reader.read(image) == MULTIPLE


def test_stable_then_release_or_switch():
    gate = CardGate()
    assert gate.update(14, 1) is None
    assert gate.update(14, 1.1) is None
    assert gate.update(None, 1.15) is None
    assert gate.update(14, 1.42) is None
    assert gate.update(14, 1.78) == "yarn"
    assert gate.update(14, 2.16) is None
    assert gate.update(None, 3.32) is None
    assert gate.update(14, 3.6) is None
    assert gate.update(14, 4) == "yarn"
    assert gate.update(42, 4.2) is None
    assert gate.update(42, 4.65) == "back"


def test_cards_privacy_mutual_exclusion_and_cancellation():
    p = Companion(0)

    def show(code, start):
        for i in range(10):
            p.observe({"card": code, "hand": True, "gesture": "thumb"}, start + i * 0.18)

    show(7, 1)
    assert p.pose(2.7) == "pet" and p.event == 1 and p.history[0]["origin"] == "card"
    show(MULTIPLE, 3)
    assert p.event == 1 and p.status(4.75)["card"] == "只展示一张卡"
    show(21, 5)
    assert p.event == 2 and p.pose(6.7) == "stars" and p.game.score == 0
    show(28, 7)
    assert p.event == 2 and p.game and not p.focus_end
    show(42, 9)
    assert p.event == 3 and p.game is None
    show(28, 11)
    assert p.event == 4 and p.pose(12.7) == "focus" and p.focus_len == 60
    show(35, 13)
    assert p.focus_len == 60 and p.event == 4
    show(42, 15)
    assert not p.focus_end and not p.memory["sessions"]
    show(35, 17)
    assert p.focus_len == 1500
    show(42, 19)
    p.command("vision", False, 21)
    old = p.event
    show(14, 22)
    assert p.event == old and p.pose(24) == "privacy" and p.status(24)["card"] is None


def test_score_packet_distinguishes_timer_from_game():
    p = Companion(0)
    p.command("game", None, 0)
    for i in range(8):
        p.command("point", [p.game.ticket, *p.game.target], i + 1)
    assert p.pose(32) == "party" and p.packet(32)[6] == 9
    p.command("focus", 10, 38)
    assert p.pose(49) == "party" and p.packet(49)[6] == 0

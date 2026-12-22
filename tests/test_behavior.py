import json
import math

import pytest
from companion import MANUAL, MOVES, POSES, Companion, GestureGate


def hand(key, gaze=(0.5, 0.5)):
    return {"hand": True, "gesture": key, "gaze": gaze, "confidence": 0.82}


@pytest.mark.parametrize("key,expected", MOVES.items())
def test_hold_then_rearm(key, expected):
    pet = Companion(0)
    for tick in range(121):
        pet.observe(hand(key), tick / 10)
        if tick == 2:
            assert pet.pose(0.2) == expected
    assert pet.event == 1 and pet.memory["bond"] == 1
    for tick in range(121, 130):
        pet.observe({}, tick / 10)
    for tick in range(130, 135):
        pet.observe(hand(key), tick / 10)
    assert pet.pose(13.5) == expected
    assert pet.event == 2 and pet.memory["bond"] == 2
    assert pet.history[0]["origin"] == "hand"


def test_uncertainty_and_brief_gaps():
    gate = GestureGate()
    for t in range(140):
        assert gate.update(t / 10, True, ["ok", "palm", None][t % 3]) is None
    gate = GestureGate()
    events = []
    for t in range(145):
        # Reporting a hand of unknown shape is not a release.
        fire = gate.update(t / 10, t % 18 not in (3, 4, 5), None if 45 <= t < 69 else "one")
        if fire:
            events.append(fire)
    assert events == ["one"]


def test_gesture_change_and_short_cooldown():
    gate = GestureGate()
    assert not gate.update(0.0, True, "ok")
    assert not gate.update(0.05, True, "ok")
    assert not gate.update(0.09, True, "ok")
    assert gate.update(0.25, True, "ok") == "ok"
    assert not any(gate.update(0.3 + t / 10, True, "palm") for t in range(8))
    assert gate.update(1.15, True, "palm") == "palm"


def test_gaze_and_sleep():
    pet = Companion(0)
    assert pet.pose(45) == "sleep"
    pet.observe({"face": True, "gaze": [1, 0]}, 46)
    assert pet.pose(46) == "sleep"
    pet.observe({"face": True, "gaze": [1.3, -0.3]}, 46.8)
    assert pet.pose(47) == "look" and pet.packet(47)[3:5] == bytes([4, 0])
    assert pet.status(47)["face"]
    assert pet.pose(49) == "idle" and pet.packet(49)[3:5] == bytes([2, 1])
    assert not pet.status(49)["face"]
    assert pet.pose(92) == "sleep"
    pet.observe(hand(None), 93)
    assert pet.pose(93) == "look"
    assert pet.event == 0
    pet.observe({"dark": True}, 93.1)
    assert not pet.status(93.2)["hand"]


def test_focus_survives_without_polling_and_only_counts_on_finish(tmp_path):
    store = tmp_path / "save"
    pet = Companion(0, store)
    pet.command("focus", 10, 0.5)
    with pytest.raises(ValueError):
        pet.command("pet", None, 1)
    with pytest.raises(ValueError):
        pet.command("focus", 60, 2)
    assert pet.packet(5.5)[6] == 50
    assert pet.pose(10.6) == "party"
    assert pet.memory["sessions"] == pet.memory["bond"] == 0
    pet.command("focus", 60, 20)
    pet.command("cancel", None, 79.5)
    assert pet.pose(81) == "idle" and pet.memory["sessions"] == 0
    pet.command("focus", 1500, 82)
    pet.command("vision", False, 92)
    assert pet.pose(1581.98) == "focus" and pet.status(1581.98)["focus"] == 1
    assert pet.pose(1582) == "party"
    assert pet.pose(1587.1) == "privacy"
    assert pet.status(1700)["sessions"] == 1
    new = Companion(1800, store)
    assert new.memory["minutes"] == 25 and new.memory["bond"] == 3
    assert not new.enabled and not new.store_error
    assert not store.with_suffix(".tmp").exists()


def test_focus_and_touch_take_precedence():
    pet = Companion(0)
    pet.command("fish", None, 0.1)
    for t in range(8):
        pet.observe(hand("heart"), 0.2 + t * 0.1)
    assert pet.event == 1 and pet.pose(0.99) == "fish"
    pet.command("focus", 10, 1.0)
    for t in range(100):
        pet.observe(hand("fist"), 1 + t * 0.1)
    assert pet.pose(10.9) == "focus" and pet.event == 2
    assert pet.pose(11.1) == "party" and pet.memory["bond"] == 1


def test_save_corruption_fails_closed(tmp_path):
    store = tmp_path / "prefs.json"
    for bad in (b"{}", b"null", b"000", b"\xff", b"[]", b'{"vision":true}'):
        store.write_bytes(bad)
        pet = Companion(0, store)
        assert not pet.enabled and pet.store_error
    store.write_text(json.dumps({**pet.memory, "brightness": 9, "vision": True}))
    pet = Companion(0, store)
    assert not pet.enabled
    pet.observe(hand("one"), 1)
    assert pet.pose(1) == "privacy" and pet.packet(1)[5] <= 3
    pet.command("vision", True, 2)
    assert pet.enabled and not pet.store_error
    assert Companion(3, store).enabled


@pytest.mark.parametrize(
    "name,value",
    [
        ("vision", 1),
        ("color", "yes"),
        ("brightness", True),
        ("brightness", 0),
        ("brightness", 8),
        ("focus", 0),
        ("focus", 59),
        ("focus", 7201),
        ("focus", math.nan),
        ("dance", None),
    ],
)
def test_invalid_command_has_no_effect(name, value):
    pet = Companion(0)
    before = pet.status(0)
    with pytest.raises(ValueError):
        pet.command(name, value, 0)
    assert before == pet.status(0)


def test_all_manual_poses_and_sequence_wrap():
    pet = Companion(0)
    pet.command("vision", False, 0)
    pet.command("color", False, 0)
    pet.command("brightness", 2, 0)
    for i in range(300):
        name = MANUAL[i % len(MANUAL)]
        pet.command(name, None, i)
        v = pet.packet(i)
        assert len(v) == 8 and v[1] == POSES.index(name) and v[2] == (i + 2) % 256
        assert v[5] == 2 and not v[7]
    assert len(pet.history) == 8 and pet.memory["bond"] == 38

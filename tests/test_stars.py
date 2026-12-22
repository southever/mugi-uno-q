import json
import math

import pytest
from companion import POSES, Companion
from stars import SITES, Stars


def target(pet):
    return [pet.game.ticket, *pet.game.target]


def hand_on_star(pet):
    x, y = pet.game.target
    return {"hand": True, "gesture": "one", "palm": [x / 12 * 0.68 + 0.16, y / 7 * 0.6 + 0.2]}


def test_timer_board_and_hand():
    p = Companion(0)
    p.command("game", None, 1)
    assert p.pose(1) == "stars"
    assert p.status(1)["game"]["left"] == 30
    _, x, y = target(p)
    packet = p.packet(1)
    assert packet[1] == POSES.index("stars") and packet[3] == 13 and packet[6] == y * 13 + x
    hand = hand_on_star(p)
    p.observe(hand, 1.13, 0.993)
    assert p.game.cursor is None
    p.observe(hand, 1.3, 1.1)
    assert p.packet(1.4)[3:5] == bytes([x, y])
    p.observe(hand, 1.48, 1.1)
    assert p.game.score == 0
    p.observe(hand, 1.51, 1.31)
    assert p.game.score == 1 and math.dist([x, y], p.game.target) >= 4
    for i in range(1, 55):
        p.observe(hand, 1.6 + i * 0.2)
    assert p.game.score == 1 and p.event == 2 and p.pose(15) == "stars"
    assert p.packet(15)[3] == 13
    # Late inferences may arrive before the periodic tick runs.
    p.observe(hand_on_star(p), 30.8)
    p.observe(hand_on_star(p), 31)
    assert p.pose(31) == "party"
    assert p.last_score == p.memory["best"] == 1 and p.game is None


def test_drops_expired_discontinuous_and_fast_contacts():
    p = Companion(0)
    p.command("game", None, 0)
    hand = hand_on_star(p)
    p.observe(hand, 1, 0.1)
    assert p.game.cursor is None
    for t in (1.2, 2.1, 2.19):
        p.observe(hand, t)
    p.observe({}, 2.24)
    p.observe(hand, 2.4)
    assert p.game.score == 0
    p.observe(hand, 2.55)
    assert p.game.score == 1


def test_record_and_privacy(tmp_path):
    saved = tmp_path / "memory.json"
    old = Companion(0).memory
    old.pop("best")
    saved.write_text(json.dumps(old))
    p = Companion(0, saved)
    assert p.enabled and p.memory["best"] == 0
    p.command("game", None, 1)
    p.observe(hand_on_star(p), 1.1)
    p.command("vision", False, 1.2)
    assert not p.status(1.3)["game"]["cursor"]
    p.observe(hand_on_star(p), 1.4)
    assert p.game.score == 0 and p.packet(1.45)[3] == 13
    first = target(p)
    for i in range(4):
        p.command("point", target(p), 2 + i)
        p.command("point", first, 2.1 + i)
        assert p.game.score == i + 1
    p.command("point", [p.game.ticket, 0, 0], 10)
    assert p.game.score == 4
    p.command("point", target(p), 31.0)
    assert p.pose(31.3) == "party"
    p = Companion(32, saved)
    assert p.memory["best"] == 4 and not p.enabled and p.memory["bond"] == 1
    p.command("game", None, 34)
    p.command("point", target(p), 35)
    assert p.pose(65) == "party" and p.memory["best"] == 4


def test_exclusive_and_no_early_reward():
    p = Companion(0)
    p.command("game", None, 1)
    for name in ("pet", "game", "focus"):
        with pytest.raises(ValueError):
            p.command(name, 60, 2)
    p.command("point", target(p), 3)
    p.command("leave", None, 4)
    assert p.memory["best"] == 0 and p.memory["bond"] == 0 and p.game is None
    p.command("focus", 60, 10)
    with pytest.raises(ValueError):
        p.command("game", None, 11)
    assert p.pose(50) == "focus"


def test_points_and_all_targets():
    g = Stars(0, 7)
    for value in (
        None,
        {},
        [True, 1, 2],
        [7, True, 3],
        [7, 13, 7],
        [7, -1, 1],
        [7, 1, -1],
        [7, 1, 9],
        [7, 5, math.nan],
        [7, 1],
        [7, 1, 2, ""],
    ):
        with pytest.raises(ValueError):
            g.click(value, 1)
    assert g.score == 0
    for site in SITES:
        g.target = site
        point = [g.ticket, *g.target]
        assert g.click(point, 1)
        assert math.dist(site, g.target) >= 4
        assert not g.click(point, 1)

"""Deterministic pet behavior. All times are monotonic seconds supplied by the caller."""

import json
import math
from collections import deque
from pathlib import Path

from cards import CARDS, CardGate
from stars import Stars

POSES = (
    "idle",
    "look",
    "sleep",
    "wave",
    "curl",
    "proud",
    "chase",
    "hop",
    "fish",
    "bubble",
    "love",
    "focus",
    "party",
    "privacy",
    "pet",
    "yarn",
    "stars",
)
MOVES = dict(
    palm="wave",
    fist="curl",
    thumb="proud",
    one="chase",
    two="hop",
    three="fish",
    ok="bubble",
    heart="love",
)
MANUAL = tuple(MOVES.values()) + ("pet", "yarn")
DURATION = dict(
    wave=2.35,
    curl=4.1,
    proud=2.6,
    chase=3.0,
    hop=2.5,
    fish=2.08,
    bubble=3.1,
    love=3.05,
    party=5.0,
    pet=2.4,
    yarn=4.65,
)
MAX_AGE = 1.6
SLEEP_AFTER = 45.0


class GestureGate:
    """A short vote confirms a pose. Only a real absence can re-arm the same pose."""

    def __init__(self):
        self.votes = deque(maxlen=5)
        self.locked = None
        self.last_fire = -100.0
        self.last_hand = -100.0

    def update(self, now, hand, key):
        if now - self.last_hand > 0.72:
            self.locked = None
            self.votes.clear()
        if hand:
            self.last_hand = now
        else:
            self.votes.clear()
            return None
        while self.votes and now - self.votes[0][0] > 0.82:
            self.votes.popleft()
        self.votes.append((now, key))
        if not key or key == self.locked or now - self.last_fire < 0.82:
            return None
        yes = [t for t, k in self.votes if k == key]
        changing = self.locked is not None
        if (
            len(yes) < (4 if changing else 3)
            or len(yes) < len(self.votes) * 0.74
            or now - yes[0] < (0.33 if changing else 0.18)
        ):
            return None
        self.last_fire, self.locked = now, key
        self.votes.clear()
        return key


class Companion:
    def __init__(self, now, store=None):
        self.store = Path(store) if store else None
        self.memory = dict(
            vision=True, color=True, brightness=5, bond=0, sessions=0, minutes=0, best=0
        )
        self.game = None
        self.cards = CardGate()
        self.card = None
        self.last_score = 0
        self.store_error = False
        if self.store and self.store.exists():
            try:
                saved = json.loads(self.store.read_bytes())
                saved.setdefault("best", 0)  # Upgrade saves made before the first game.
                for k, default in self.memory.items():
                    if type(saved.get(k)) is not type(default) or saved[k] < 0:
                        raise ValueError(k)
                if not 1 <= saved["brightness"] <= 7:
                    raise ValueError("brightness")
                self.memory.update({k: saved[k] for k in self.memory})
            except (OSError, TypeError, ValueError, AttributeError):
                self.memory["vision"] = False
                self.store_error = True
        self.gate = GestureGate()
        self.last_target = self.last_action = self.boot = now
        self.last_seen = self.last_observation = -100.0
        self.last_hand = self.last_face = -100.0
        self.until = self.focus_end = self.focus_len = 0.0
        self.gaze = [0.5, 0.5]
        self.event = 0
        self.motion, self.origin = "idle", "boot"
        self.key = self.candidate = self.quality = None
        self.faces = 0
        self.history = deque(maxlen=8)
        self.last_gain = -100.0

    def save(self):
        if self.store:
            tmp = self.store.with_suffix(".tmp")
            try:
                self.store.parent.mkdir(exist_ok=True, parents=True)
                tmp.write_text(json.dumps(self.memory), encoding="utf8")
                tmp.replace(self.store)
                self.store_error = False
            except OSError:
                self.store_error = True

    @property
    def enabled(self):
        return self.memory["vision"]

    def forget_view(self, keep_card=False):
        if not keep_card:
            self.cards = CardGate()
            self.card = None
        if self.game:
            self.game.clear()
        self.gate = GestureGate()
        self.last_seen = self.last_observation = self.last_hand = self.last_face = -100.0
        self.faces = 0
        self.gaze[:] = [0.5, 0.5]
        self.candidate = self.quality = None

    def trigger(self, motion, now, origin, key=None):
        self.motion, self.origin, self.key = motion, origin, key
        self.event += 1
        self.last_action = now
        self.last_target = now
        self.until = now + DURATION[motion]
        self.history.appendleft(
            {"motion": motion, "origin": origin, "gesture": key, "event": self.event}
        )
        if origin in ("hand", "touch", "card") and now - self.last_gain >= 8.0:
            self.last_gain = now
            self.memory["bond"] += 1
            self.save()

    def command(self, action, value, now):
        self.tick(now)
        if self.game and action in (*MANUAL, "focus", "game"):
            raise ValueError("请先结束摘星")
        if action == "game":
            if self.focus_end:
                raise ValueError("专注中，请先结束本次计时")
            self.forget_view(keep_card=True)
            self.until = 0.0
            self.event += 1
            self.game = Stars(now, self.event)
            self.origin, self.key = "stars", None
            self.last_action = self.last_target = now
        elif action == "point":
            if self.game and self.game.click(value, now):
                self.event += 1
                self.last_action = now
        elif action == "leave":
            if self.game:
                self.game = None
                self.last_target = now
                self.event += 1
                self.origin = "leave"
        elif action in MANUAL:
            if self.focus_end:
                raise ValueError("专注中，请先结束本次计时")
            self.trigger(action, now, "touch")
        elif action == "focus":
            if self.focus_end or type(value) is not int or not (value == 10 or 60 <= value <= 7200):
                raise ValueError("计时已开始或时长无效")
            self.focus_len, self.focus_end = value, now + value
            self.until = 0.0
            self.event += 1
            self.key = None
            self.origin = "timer"
        elif action == "cancel":
            if self.focus_end:
                self.focus_end = self.focus_len = 0.0
                self.last_target = now
                self.event += 1
        elif action in ("vision", "color", "brightness"):
            if action == "brightness":
                if type(value) is not int or not 1 <= value <= 7:
                    raise ValueError("亮度请设为 1 到 7")
            elif type(value) is not bool:
                raise ValueError("设置无效")
            if action == "vision" and value != self.enabled:
                self.forget_view()
                self.until = 0.0
                self.last_target = now
                self.event += 1
                self.key = None
                self.origin = "switch"
            self.memory[action] = value
            self.save()
        else:
            raise ValueError("未知动作")

    def read_card(self, code, now, captured):
        action = self.cards.update(code, captured)
        self.card = None
        if code is None:
            return False
        self.gate = GestureGate()
        self.last_seen = self.last_hand = self.last_face = -100.0
        self.faces = 0
        self.candidate = self.quality = None
        self.card = CARDS[code][1] if code in CARDS else "只展示一张卡"
        if self.game:
            self.game.clear()
        if action == "back":
            self.command("leave" if self.game else "cancel", None, now)
        elif action and not self.game and not self.focus_end:
            if action in ("minute", "study"):
                self.command("focus", 60 if action == "minute" else 1500, now)
            elif action == "game":
                self.command("game", None, now)
            else:
                self.trigger(action, now, "card")
        return True

    def observe(self, obs, now, captured=None):
        if not self.enabled:
            return
        if obs.get("error") or obs.get("dark"):
            self.forget_view()
            return
        if now - self.last_observation > MAX_AGE:
            self.forget_view()
        self.last_observation = now
        stamp = now if captured is None else captured
        if self.read_card(obs.get("card"), now, stamp):
            return
        hand = bool(obs.get("hand"))
        if self.game:
            if hand:
                self.last_hand = now
            if self.game.observe(obs.get("palm") if hand else None, stamp, now):
                self.event += 1
                self.last_action = now
            return
        key = obs.get("gesture") if hand else None
        self.candidate = key if key in MOVES else None
        self.quality = obs.get("confidence") if self.candidate else None
        if hand:
            self.last_hand = now
        if obs.get("face"):
            self.faces = self.faces + 1 if now - self.last_face < 2.2 else 1
            self.last_face = now
        elif "face" in obs:
            self.faces = 0
        if hand or (obs.get("face") and self.faces >= 2):
            if "gaze" in obs:
                alpha = 0.48 if now - self.last_seen < 0.5 else 1.0
                for i, val in enumerate(obs["gaze"]):
                    self.gaze[i] += alpha * (min(1.0, max(0.0, val)) - self.gaze[i])
            self.last_seen = self.last_target = now
        fire = self.gate.update(now, hand, self.candidate)
        if fire and not self.focus_end and (self.origin == "hand" or now >= self.until):
            self.trigger(MOVES[fire], now, "hand", fire)

    def tick(self, now):
        if self.game and now >= self.game.end:
            self.last_score = self.game.score
            self.game = None
            if self.last_score > 0:
                self.memory["best"] = max(self.last_score, self.memory["best"])
                self.memory["bond"] += 1
                self.save()
            self.trigger("party", now, "stars")
        if self.focus_end and now >= self.focus_end:
            if self.focus_len >= 60:
                self.memory["minutes"] += self.focus_len // 60
                self.memory["sessions"] += 1
                self.memory["bond"] += 3
                self.save()
            self.focus_end = self.focus_len = 0.0
            self.trigger("party", now, "timer")
        if self.last_observation >= 0 and now - self.last_observation > MAX_AGE:
            self.forget_view()

    def pose(self, now):
        self.tick(now)
        if self.game:
            return "stars"
        if self.focus_end:
            return "focus"
        if now < self.until:
            return self.motion
        if not self.enabled:
            return "privacy"
        if now - self.last_seen < 1.75:
            # A pointing finger keeps its spark even if the initial response is over.
            if self.gate.locked == "one" and self.candidate == "one":
                return "chase"
            return "look"
        if now - self.last_target >= SLEEP_AFTER:
            return "sleep"
        return "idle"

    def packet(self, now):
        pose = self.pose(now)
        if self.game:
            cursor = self.game.pointer(now) or [13, 0]
            x, y = self.game.target
            return bytes(
                (
                    1,
                    POSES.index(pose),
                    self.event & 255,
                    round(cursor[0]),
                    round(cursor[1]),
                    self.memory["brightness"],
                    13 * y + x,
                    int(self.memory["color"]),
                )
            )
        follow = now - self.last_seen < 1.75
        gx = round(self.gaze[0] * 5 - 2.5) if follow else 0
        gy = round(self.gaze[1] * 3 - 1.5) if follow else 0
        progress = int(100 * (1 - (self.focus_end - now) / self.focus_len)) if self.focus_end else 0
        if pose == "party" and self.origin == "stars":
            progress = 1 + min(self.last_score, 99)
        brightness = self.memory["brightness"]
        if pose in ("sleep", "privacy"):
            brightness = min(brightness, 3)
        return bytes(
            (
                1,
                POSES.index(pose),
                self.event & 255,
                max(0, min(4, gx + 2)),
                max(0, min(2, gy + 1)),
                brightness,
                max(0, min(100, progress)),
                int(self.memory["color"]),
            )
        )

    def status(self, now):
        pose = self.pose(now)
        return dict(
            self.memory,
            pose=pose,
            event=self.event,
            source=self.origin,
            action=self.motion,
            gesture=self.key,
            age=round(now - self.last_action, 2),
            gaze=[round(x, 3) for x in self.gaze] if now - self.last_seen < 1.75 else [0.5, 0.5],
            hand=now - self.last_hand < 0.65,
            face=self.faces >= 2 and now - self.last_face < 1.7,
            candidate=self.candidate,
            card=self.card if now - self.last_observation < 0.8 else None,
            score=self.quality,
            store_error=self.store_error,
            history=list(self.history),
            focus=math.ceil(max(0.0, self.focus_end - now)),
            game=self.game.status(now) if self.game else None,
            last_score=self.last_score,
            duration=self.focus_len,
            uptime=int(now - self.boot),
        )

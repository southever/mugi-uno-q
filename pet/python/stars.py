"""One game, owned by the UNO Q. Coordinates use the LED grid (13 by 8)."""

import math
from random import choice

ROUND = 30.0
SITES = tuple((x, y) for x in range(1, 12) for y in range(1, 7) if y <= 4 or abs(x - 6) >= 3)


def scale(v, margin, last):
    return last * min(1.0, max(0.0, (v - margin) / (1 - 2 * margin)))


class Stars:
    def __init__(self, now, ticket):
        self.end = now + ROUND
        self.target = choice(SITES)
        self.score = 0
        self.ticket = ticket
        self.since = now
        self.clear()

    def clear(self):
        self.cursor = None
        self.last = -100.0
        self.contact = None

    def pointer(self, now):
        if now - self.last <= 0.65:
            return self.cursor
        return None

    def catch(self, now):
        self.score += 1
        self.ticket += 1
        self.target = choice([site for site in SITES if math.dist(self.target, site) >= 4])
        self.since = now
        self.contact = None
        return True

    def click(self, point, now):
        if (
            type(point) is not list
            or len(point) != 3
            or type(point[0]) is not int
            or any(type(v) not in (int, float) for v in point[1:])
            or not (0 <= point[1] <= 12 and 0 <= point[2] <= 7)
        ):
            raise ValueError("星星坐标无效")
        # A repeated command from a slow window cannot score on a later star.
        if point[0] != self.ticket or math.dist(point[1:], self.target) > 1.25 or now >= self.end:
            return False
        return self.catch(now)

    def observe(self, palm, captured, now):
        if captured < self.since or captured <= self.last or now >= self.end:
            return False
        if not palm or now - captured > 0.65 or not all(math.isfinite(v) for v in palm):
            self.contact = None
            return False
        if captured - self.last > 0.55:
            self.contact = None
        self.last = captured
        self.cursor = [round(scale(palm[0], 0.16, 12), 2), round(scale(palm[1], 0.20, 7), 2)]
        if math.dist(self.cursor, self.target) > 1.45:
            self.contact = None
        elif self.contact is None:
            self.contact = captured
        elif captured - self.contact >= 0.13:
            return self.catch(now)
        return False

    def status(self, now):
        return dict(
            target=list(self.target),
            cursor=self.pointer(now),
            score=self.score,
            left=math.ceil(max(0, self.end - now)),
            ticket=self.ticket,
        )

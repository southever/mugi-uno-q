"""Typed boundary around the synchronous Arduino Bridge RPC."""

import asyncio
import logging
import time

from companion import POSES


class Matrix:
    def __init__(self, pet, call):
        self.pet, self.call = pet, call
        self.lock = asyncio.Lock()
        self.reply = None
        self.last_ack = -100.0
        self.count = self.errors = 0
        self.rtt = 0.0

    async def sync(self):
        async with self.lock:
            start = time.monotonic()
            packet = self.pet.packet(start)
            try:
                response = bytes(
                    await asyncio.to_thread(self.call, "mugi.sync", packet, timeout=0.6)
                )
                if (
                    len(response) != 111
                    or response[:3] != packet[:3]
                    or max(response[3:5]) > 7
                    or max(response[7:]) > packet[5]
                ):
                    raise ValueError("invalid mugi.sync response")
            except Exception as exc:
                self.errors += 1
                if self.errors % 30 == 1:
                    logging.warning("Matrix unavailable: %s", type(exc).__name__)
                self.reply = None
                return False
            self.last_ack = time.monotonic()
            self.rtt = round((self.last_ack - start) * 1000, 1)
            self.reply = response
            self.count += 1
            return True

    async def run(self):
        while True:
            ok = await self.sync()
            await asyncio.sleep(0.12 if ok else 0.75)

    def status(self, now):
        reply = self.reply
        ok = bool(reply) and now - self.last_ack < 1.25
        result = dict(online=ok, acknowledgements=self.count, errors=self.errors)
        if ok:
            result.update(
                pose=POSES[reply[1]],
                seq=reply[2],
                leds=list(reply[3:5]),
                frame=int.from_bytes(reply[5:7], "little"),
                pixels="".join(map(str, reply[7:])),
                rtt=self.rtt,
            )
        return result

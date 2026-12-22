"""One-frame mailbox shared by the USB relay and a directly attached FF-Camera."""

import asyncio
import json
import logging
import sys
import time
from collections import deque
from contextlib import suppress
from pathlib import Path

from companion import MAX_AGE
from direct import find_camera
from runtime import isolated_env, prepare

HERE = Path(__file__).resolve().parent
MAX_FRAME = 384 * 1024


async def reap(process):
    if process and process.returncode is None:
        with suppress(ProcessLookupError):
            process.terminate()
        try:
            await asyncio.wait_for(process.wait(), timeout=1.0)
        except TimeoutError:
            with suppress(ProcessLookupError):
                process.kill()
            await process.wait()


class Camera:
    def __init__(self, pet):
        self.pet = pet
        self.jobs = []
        self.latest = None
        self.available = asyncio.Event()
        self.times = deque(maxlen=24)
        self.received = self.processed = self.dropped = 0
        self.ms = self.delay = 0.0
        self.direct = None
        self.preparation = None
        self.source = None
        self.last_in = self.last_out = -100.0
        self.engine = "off"
        self.camera_fault = self.dark = False
        self.gain = 1.0

    async def start(self):
        if self.pet.enabled and not self.jobs:
            self.engine = "loading"
            self.jobs = [asyncio.create_task(self.detect()), asyncio.create_task(self.capture())]

    async def stop(self):
        for job in self.jobs:
            job.cancel()
        await asyncio.gather(*self.jobs, return_exceptions=True)
        self.jobs.clear()
        self.clear()
        self.engine = "off"
        self.direct = None
        self.camera_fault = False

    def clear(self):
        self.latest = self.source = None
        self.available.clear()
        self.last_in = self.last_out = -100.0
        self.dark = False
        self.gain = 1.0
        self.times.clear()
        self.pet.forget_view()

    def push(self, data, source, now):
        if (
            not self.pet.enabled
            or (self.direct and source != "direct")
            or not 4 <= len(data) <= MAX_FRAME
            or not data.startswith(b"\xff\xd8")
            or not data.endswith(b"\xff\xd9")
        ):
            return False
        if self.source != source or now - self.last_in > MAX_AGE:
            self.clear()
        if self.latest is not None:
            self.dropped += 1
        self.last_in, self.source = now, source
        self.received += 1
        self.latest = now, data, source
        self.available.set()
        return True

    async def capture(self):
        while True:
            node = find_camera()
            if node is None:
                self.camera_fault = False
                await asyncio.sleep(1.5)
                continue
            self.direct = node
            self.clear()
            child = None
            try:
                child = await asyncio.create_subprocess_exec(
                    sys.executable, HERE / "direct.py", node, stdout=asyncio.subprocess.PIPE
                )
                while True:
                    async with asyncio.timeout(4.0):
                        length = int.from_bytes(await child.stdout.readexactly(4), "big")
                        if not 4 <= length <= MAX_FRAME:
                            raise ValueError("UVC packet length")
                        data = await child.stdout.readexactly(length)
                    self.camera_fault = False
                    self.push(data, "direct", time.monotonic())
                    del data
            except (OSError, ValueError, EOFError, TimeoutError):
                self.camera_fault = True
            finally:
                await reap(child)
                self.direct = None
                self.clear()
            await asyncio.sleep(2.0)

    async def detect(self):
        while True:
            worker = None
            try:
                self.engine = "loading"
                # Cancelling to_thread cannot stop a running installation. A quick
                # off/on cycle must rejoin it rather than clear its staging folder.
                if self.preparation is None or self.preparation.done():
                    self.preparation = asyncio.create_task(asyncio.to_thread(prepare))
                exe, model = await asyncio.shield(self.preparation)
                worker = await asyncio.create_subprocess_exec(
                    exe,
                    HERE / "vision.py",
                    model,
                    env=isolated_env(),
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                )
                hello = await asyncio.wait_for(worker.stdout.readline(), 65)
                if not json.loads(hello).get("ready"):
                    raise RuntimeError("missing worker greeting")
                self.engine = "ready"
                await self.consume(worker)
            except Exception as exc:
                logging.warning("Vision restarting: %s", str(exc)[:150])
                self.engine = "error"
                self.clear()
            finally:
                await reap(worker)
            await asyncio.sleep(4.0)

    async def consume(self, worker):
        while True:
            try:
                await asyncio.wait_for(self.available.wait(), 0.75)
            except TimeoutError:
                if worker.returncode is not None:
                    raise RuntimeError("vision exited")
                if self.source and time.monotonic() - self.last_in > MAX_AGE:
                    self.clear()
                continue
            if self.latest is None:
                continue
            captured, data, source = self.latest
            self.available.clear()
            self.latest = None
            if time.monotonic() - captured > 0.65:
                self.dropped += 1
                continue
            async with asyncio.timeout(3.0):
                worker.stdin.write(len(data).to_bytes(4, "big") + data)
                del data
                await worker.stdin.drain()
                result = json.loads(await worker.stdout.readline())
            now = time.monotonic()
            if not self.pet.enabled or source != self.source or now - captured > MAX_AGE:
                continue
            self.processed += 1
            self.last_out = now
            self.delay = round((now - captured) * 1000, 1)
            self.dark = bool(result.get("dark"))
            self.gain = result.get("gain", 1.0)
            self.engine = "error" if result.get("error") else "ready"
            self.pet.observe(result, now, captured)
            if result.get("ms") is not None:
                self.ms = result["ms"]
                self.times.append(now)
            else:
                self.times.clear()
            if self.dark:
                await asyncio.sleep(0.45)
            elif (
                self.pet.pose(now) in ("sleep", "focus")
                and not result.get("hand")
                and "card" not in result
            ):
                await asyncio.sleep(0.47)

    def status(self, now):
        fresh = now - self.last_in < MAX_AGE
        if not self.pet.enabled:
            state = "off"
        elif self.camera_fault or self.engine == "error":
            state = "error"
        elif not fresh:
            state = "missing"
        elif self.engine == "loading" or self.last_out < 0:
            state = "loading"
        elif now - self.last_out > MAX_AGE:
            state = "stalled"
        elif self.dark:
            state = "dark"
        else:
            state = "live"
        fps = None
        if len(self.times) > 1 and state == "live":
            fps = round((len(self.times) - 1) / max(0.001, self.times[-1] - self.times[0]), 1)
        return dict(
            state=state,
            camera=self.source if fresh else None,
            direct=self.direct is not None,
            engine=self.engine,
            fps=fps,
            gain=self.gain if state == "live" else 1.0,
            received=self.received,
            processed=self.processed,
            dropped=self.dropped,
            ms=self.ms if state == "live" else None,
            delay=self.delay if state == "live" else None,
        )

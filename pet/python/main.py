"""UNO Q Arduino App. The only control endpoint is a local Unix socket."""

import asyncio
import os
import socket
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

sys.dont_write_bytecode = True

import uvicorn
from arduino.app_utils import Bridge
from camera import MAX_FRAME, Camera
from companion import Companion
from fastapi import FastAPI, HTTPException, Request
from matrix import Matrix
from runtime import CACHE, ROOT

pet = Companion(time.monotonic(), ROOT / "data" / "mugi.json")
matrix = Matrix(pet, Bridge.call)
camera = Camera(pet)
actions = asyncio.Lock()


@asynccontextmanager
async def lifespan(_app):
    job = asyncio.create_task(matrix.run())
    await camera.start()
    try:
        yield
    finally:
        job.cancel()
        await camera.stop()
        await asyncio.gather(job, return_exceptions=True)


api = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def validate(request, mime, minimum, maximum):
    # Browsers are never clients. Only the desktop host talks through the USB tunnel.
    if "origin" in request.headers or "sec-fetch-site" in request.headers:
        raise HTTPException(403, "native requests only")
    if request.headers.get("content-type", "").split(";")[0].strip() != mime:
        raise HTTPException(415, "invalid content type")
    length = request.headers.get("content-length", "")
    if not length.isdecimal() or len(length) > 8 or not minimum <= int(length) <= maximum:
        raise HTTPException(413, "invalid length")


@api.get("/state")
async def state():
    now = time.monotonic()
    return {
        "app": "mugi/1",
        "pet": pet.status(now),
        "mcu": matrix.status(now),
        "vision": camera.status(now),
    }


@api.post("/action")
async def action(request: Request):
    validate(request, "application/json", 1, 256)
    async with actions:
        try:
            payload = await request.json()
            op = payload["action"]
            if not isinstance(op, str):
                raise ValueError("invalid action")
            pet.command(op, payload.get("value"), time.monotonic())
        except (KeyError, ValueError, TypeError) as exc:
            raise HTTPException(400, str(exc)) from None
        if op == "vision":
            if pet.enabled:
                await camera.start()
            else:
                await camera.stop()
        await matrix.sync()
        return await state()


@api.post("/frame")
async def frame(request: Request):
    if not pet.enabled or camera.direct:
        raise HTTPException(409, "relay inactive")
    validate(request, "image/jpeg", 4, MAX_FRAME)
    if not camera.push(await request.body(), "usb", time.monotonic()):
        raise HTTPException(400, "frame rejected")
    return {"received": camera.received}


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    path = Path(CACHE / "mugi.sock")
    if path.is_socket():
        path.unlink()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.bind(str(path))
        os.chmod(path, 0o600)
        server = uvicorn.Server(uvicorn.Config(api, access_log=False, log_level="warning"))
        server.run(sockets=[sock])

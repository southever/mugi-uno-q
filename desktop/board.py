"""USB-only link. Never pick the first phone or guess by COM port number."""

import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
from contextlib import suppress
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path(getattr(sys, "_MEIPASS", PROJECT))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
APP_PATH = "/home/arduino/ArduinoApps/mugi"
SOCKET = f"localfilesystem:{APP_PATH}/.cache/mugi.sock"


class BoardError(Exception):
    pass


def adb_path():
    for path in (
        ROOT / "platform-tools/adb.exe",
        PROJECT / ".local/bin/platform-tools/adb.exe",
        Path(sys.executable).parent / "platform-tools/adb.exe",
    ):
        if path.is_file():
            return path
    if command := shutil.which("adb"):
        return Path(command)
    raise BoardError("未找到 Android Platform Tools")


def adb(*args, timeout=8):
    result = subprocess.run(
        [adb_path(), *args], capture_output=True, timeout=timeout, creationflags=NO_WINDOW
    )
    if result.returncode:
        raise BoardError(result.stderr.decode("utf8", "replace").strip()[:140] or "USB 连接失败")
    return result.stdout.decode("utf8", "replace").strip()


def candidates():
    if os.name != "nt":
        return None
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Enum\USB\VID_2341&PID_0078"
        ) as key:
            return {winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])}
    except OSError:
        return set()


def identify():
    eligible = candidates()
    serials = []
    for row in adb("devices").splitlines():
        fields = row.split()
        if len(fields) != 2 or fields[1] != "device":
            continue
        name = fields[0]
        if eligible is not None and name not in eligible:
            continue
        model = adb("-s", name, "shell", "cat /proc/device-tree/model").strip("\0")
        if model in ("Arduino SA,Imola", "Arduino UNO Q"):
            serials.append(name)
    if len(serials) != 1:
        raise BoardError("请只连接一块 UNO Q" if serials else "等待 UNO Q 通过 USB 连接")
    return serials[0]


class Link:
    def __init__(self):
        self.serial, self.port = None, None
        self.local = threading.local()

    def open(self):
        self.close()
        serial = identify()
        port = int(adb("-s", serial, "forward", "tcp:0", SOCKET))
        self.serial, self.port = serial, port
        try:
            if self.request("GET", "/state").get("app") != "mugi/1":
                raise BoardError("设备上没有运行麦芽")
        except Exception:
            self.close()
            raise

    def close(self):
        if self.port:
            serial, port = self.serial, self.port
            self.serial = self.port = None
            with suppress(OSError, subprocess.SubprocessError, BoardError):
                adb("-s", serial, "forward", "--remove", f"tcp:{port}", timeout=3)

    def request(self, method, path, body=None):
        port = self.port
        if not port:
            raise BoardError("开发板未连接")
        conn = getattr(self.local, "connection", None)
        if conn is None or conn.port != port:
            if conn:
                conn.close()
            conn = self.local.connection = http.client.HTTPConnection(
                "127.0.0.1", port, timeout=2.5
            )
        binary = isinstance(body, bytes)
        payload = body if binary or body is None else json.dumps(body).encode()
        headers = {"Content-Type": "image/jpeg" if binary else "application/json"}
        try:
            conn.request(method, path, payload, headers)
            response = conn.getresponse()
            data = json.loads(response.read())
        except (OSError, http.client.HTTPException, ValueError):
            conn.close()
            raise BoardError("等待板上的麦芽应用启动") from None
        if response.status != 200:
            raise BoardError(str(data.get("detail", "板端响应异常")))
        return data

"""Inspect, install or start Mugi without overwriting unrelated Arduino Apps."""

import argparse
import base64
import hashlib
import json
import shlex
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from fetch_runtime import prepare

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
from board import APP_PATH, BoardError, Link, adb, identify  # noqa: E402

SOURCE = ROOT / "pet"
TARGET = "user:mugi"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def manifest():
    prepare(check=True)
    items = [
        "app.yaml",
        "sketch/sketch.ino",
        "sketch/Mugi.h",
        "sketch/sketch.yaml",
        "assets/runtime.lock.json",
        "assets/NOTICE.md",
        "python/gesture_weights.npz",
    ]
    items += [p.relative_to(SOURCE).as_posix() for p in sorted((SOURCE / "python").glob("*.py"))]
    items += [
        "assets/" + item["file"]
        for item in json.loads((SOURCE / "assets/runtime.lock.json").read_bytes())
    ]
    assert all((SOURCE / item).resolve().is_relative_to(SOURCE) for item in items)
    return {item: digest(SOURCE / item) for item in items}


def remote_hashes(shell, files):
    code = f"""
from pathlib import Path
import hashlib,json
base=Path({APP_PATH!r})
assert base.resolve()==base
items={{}}
for name in {list(files)!r}:
    p=base/name
    if p.resolve()!=p:raise RuntimeError("unexpected link")
    if p.is_file():
        with p.open('rb') as f:
            items[name]=hashlib.file_digest(f,'sha256').hexdigest()
print(json.dumps(items))
"""
    return json.loads(shell("python3 -c " + shlex.quote(code), timeout=80))


def app_list(shell):
    rows = json.loads(shell("arduino-app-cli app list --format json"))["apps"]
    for item in rows:
        encoded = item["id"]
        if ":" in encoded:
            item["key"] = encoded
        else:
            item["key"] = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode()
    return rows


def boot_app(shell):
    info = json.loads(shell("arduino-app-cli properties get default --format json"))
    return (info.get("app") or {}).get("FullPath")


def boot(shell, on):
    current = boot_app(shell)
    if current not in (None, APP_PATH):
        raise BoardError("已有其他默认应用，保留原设置")
    target = TARGET if on else "none"
    shell("arduino-app-cli properties set default " + target)
    if boot_app(shell) != (APP_PATH if on else None):
        raise BoardError("默认应用设置未生效")
    print("开机运行麦芽" if on else "已取消麦芽自启")


def wait_ready(seconds, require_vision=True):
    start = time.monotonic()
    conn = Link()
    reason = "未连接"
    try:
        while time.monotonic() - start < seconds:
            try:
                if conn.port is None:
                    conn.open()
                info = conn.request("GET", "/state")
                v = info["vision"]
                if info["mcu"]["online"] and (
                    not require_vision or not info["pet"]["vision"] or v["engine"] == "ready"
                ):
                    print(
                        json.dumps(
                            {
                                "ready_after": round(time.monotonic() - start, 1),
                                "pose": info["mcu"]["pose"],
                                "replies": info["mcu"]["acknowledgements"],
                                "errors": info["mcu"]["errors"],
                                "vision": v["engine"],
                                "camera": v["state"],
                            },
                            ensure_ascii=False,
                        )
                    )
                    return info
                reason = "等待单片机与视觉引擎，当前视觉状态为 " + v["engine"]
            except (BoardError, OSError, subprocess.SubprocessError) as err:
                reason = str(err)
                conn.close()
            time.sleep(1)
    finally:
        conn.close()
    raise BoardError(reason)


def export_zip(shell, serial, output, files):
    output.parent.mkdir(exist_ok=True, parents=True)
    path = shell("mktemp -d /home/arduino/.cache/mugi-export.XXXXXXXX")
    if (
        not path.startswith("/home/arduino/.cache/mugi-export.")
        or "/" in path.split("mugi-export.")[-1]
    ):
        raise BoardError("导出目录异常")
    src = path + "/Mugi.zip"
    staging = output.with_suffix(".part")
    try:
        shell("arduino-app-cli app export user:mugi " + src, timeout=240)
        adb("-s", serial, "pull", src, str(staging), timeout=240)
        with zipfile.ZipFile(staging) as archive:
            assert archive.testzip() is None
            # App Lab archives are rooted at the app's directory, even on Windows.
            packed = [p.filename for p in archive.infolist() if not p.is_dir()]
            if not all(k.startswith("mugi/") for k in packed) or len(packed) != len(set(packed)):
                raise BoardError("App Lab 导出目录或重名条目异常")
            contents = {k.removeprefix("mugi/") for k in packed}
            if contents != set(files):
                raise BoardError(
                    "导出清单有差异 " + repr(sorted(contents.symmetric_difference(files))[:8])
                )
            for name, expected in files.items():
                with archive.open("mugi/" + name) as stream:
                    assert hashlib.file_digest(stream, "sha256").hexdigest() == expected, name
        staging.replace(output)
        print(f"应用包已逐文件核验，共 {len(files)} 个文件。{output}")
    finally:
        shell(f"rm -f {src}; rmdir {path}")
        staging.unlink(missing_ok=True)


def deploy(mode):
    serial = identify()

    def shell(command, timeout=15):
        return adb("-s", serial, "shell", command, timeout=timeout)

    if mode.remove_default:
        boot(shell, False)
        return
    if mode.autostart_only:
        if not any(a["key"] == TARGET for a in app_list(shell)):
            raise BoardError("板上未安装麦芽")
        boot(shell, True)
        return
    files = manifest()
    apps = app_list(shell)
    installed = next((a for a in apps if a["key"] == TARGET), None)
    existing = remote_hashes(shell, files)
    changes = [k for k, v in files.items() if existing.get(k) != v]
    print(
        f"设备文件一致 {len(files) - len(changes)}/{len(files)}，默认启动 {boot_app(shell) == APP_PATH}"
    )
    if changes and not mode.install:
        raise BoardError("存在差异 " + repr(changes[:6]) + "，使用 --install 安装")
    if mode.install:
        if any(
            item["status"] not in {"stopped", "uninitialized"} and item["key"] != TARGET
            for item in apps
        ):
            raise BoardError("其他应用仍在使用开发板，请先在 App Lab 保存并停止")
        if existing and (
            "python/gesture_weights.npz" not in existing or "sketch/Mugi.h" not in existing
        ):
            raise BoardError("现有 mugi 目录与本项目不符，不覆盖")
        if not existing and shell(f"test ! -e {APP_PATH} || echo exists"):
            raise BoardError("已有同名目录，不覆盖")
        if changes:
            # Keep the data directory intact. Only move complete, checked copies into place.
            stage = shell("mktemp -d /home/arduino/.cache/mugi-deploy.XXXXXXXX")
            if (
                not stage.startswith("/home/arduino/.cache/mugi-deploy.")
                or "/" in stage.split("mugi-deploy.")[-1]
            ):
                raise BoardError("安装目录异常")
            for i, name in enumerate(changes):
                adb("-s", serial, "push", str(SOURCE / name), stage + f"/{i}", timeout=150)
            code = f"""
from pathlib import Path
import hashlib
base=Path({APP_PATH!r})
stage=Path({stage!r})
pending={[(k, files[k]) for k in changes]!r}
for i,(name,expected) in enumerate(pending):
    with (stage/str(i)).open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()==expected
    assert (base/name).resolve()==base/name
for i,(name,expected) in enumerate(pending):
    dest=base/name
    dest.parent.mkdir(exist_ok=True,parents=True)
    (stage/str(i)).replace(dest)
stage.rmdir()
"""
            shell("python3 -c " + shlex.quote(code), timeout=130)
            if remote_hashes(shell, files) != files:
                raise BoardError("安装校验失败")
        if changes or not installed or installed["status"] != "running" or mode.restart:
            print("正在启动板端应用", flush=True)
            verb = "restart" if installed and installed["status"] == "running" else "start"
            last = shell(f"arduino-app-cli app {verb} " + APP_PATH, timeout=480)
            print(last[-220:])
    if mode.export:
        export_zip(shell, serial, mode.export, files)
    if mode.check or mode.install:
        wait_ready(180 if mode.install else 30)
    if mode.autostart:
        boot(shell, True)


if __name__ == "__main__":
    # App Lab prints Unicode check marks even when a Windows pipe uses GBK.
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument(
        "--install", action="store_true", help="Sync changed files, start and verify"
    )
    actions.add_argument(
        "--check", action="store_true", help="Verify asset, source and online state"
    )
    actions.add_argument("--export", type=Path, help="Build a checked App Lab ZIP from the board")
    actions.add_argument("--remove-default", action="store_true", help="Remove Mugi from startup")
    actions.add_argument(
        "--autostart-only", action="store_true", help="Set installed Mugi as default"
    )
    parser.add_argument(
        "--autostart", action="store_true", help="Set default after a successful install"
    )
    parser.add_argument("--restart", action="store_true", help="Restart even if all files match")
    args = parser.parse_args()
    if (args.autostart or args.restart) and not args.install:
        parser.error("--autostart and --restart require --install")
    try:
        deploy(args)
    except (BoardError, OSError, subprocess.SubprocessError, ValueError) as exc:
        raise SystemExit(str(exc)) from None

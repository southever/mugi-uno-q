"""Native window for Mugi. The embedded app keeps running after this window closes."""

import argparse
import ctypes
import json
import subprocess
import sys
import threading
import time

from board import ROOT, BoardError, Link
from relay import Relay


class Session:
    def __init__(self, capture=True):
        self.link = Link()
        self.relay = Relay(self.link)
        self.quit = threading.Event()
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self.monitor, daemon=True)
        self.snapshot = {"connected": False, "message": "正在连接麦芽"}
        self.capture = capture

    def start(self):
        self.relay.start()
        self.thread.start()

    def publish(self, info):
        should_open = (
            self.capture
            and info["pet"]["vision"]
            and not info["vision"]["direct"]
            and info["mcu"]["online"]
            and not self.quit.is_set()
        )
        self.relay.period = 0.23 if info["vision"]["state"] == "dark" else 0.078
        self.relay.toggle(should_open)
        self.snapshot = {
            **info,
            "connected": True,
            "relay": self.relay.state if self.capture else "disabled",
        }

    def monitor(self):
        while not self.quit.is_set():
            try:
                with self.lock:
                    if not self.link.port:
                        self.link.open()
                    if self.quit.is_set():
                        self.link.close()
                        return
                    self.publish(self.link.request("GET", "/state"))
                self.quit.wait(0.13)
            except (BoardError, OSError, subprocess.SubprocessError, KeyError, ValueError) as exc:
                with self.lock:
                    self.relay.toggle(False)
                    self.snapshot = {"connected": False, "message": str(exc)[:120]}
                    self.link.close()
                self.quit.wait(1.6)

    def command(self, name, value):
        with self.lock:
            if self.quit.is_set():
                raise BoardError("已关闭")
            if name == "vision" and value is False:
                self.relay.toggle(False)
            info = self.link.request("POST", "/action", {"action": name, "value": value})
            self.publish(info)
            return self.snapshot

    def close(self):
        self.quit.set()
        self.relay.close()
        if self.thread.is_alive():
            self.thread.join(timeout=3.0)
        self.link.close()


class WindowAPI:
    def __init__(self, session):
        self._session = session
        self._window = None
        self._full_size = (1120, 740)

    def state(self):
        return self._session.snapshot

    def command(self, name, value=None):
        try:
            return self._session.command(name, value)
        except (BoardError, OSError, subprocess.SubprocessError) as exc:
            return {"error": str(exc)[:100]}

    def preview(self):
        return self._session.relay.preview()

    def compact(self, active):
        if active:
            self._full_size = self._window.width, self._window.height
            self._window.resize(435, 396)
        else:
            self._window.resize(*self._full_size)
        self._window.on_top = bool(active)


def window(session, hidden):
    import webview

    api = WindowAPI(session)
    html = (ROOT / "dist" / "Mugi.html").read_text(encoding="utf8")
    html = html.replace('<body data-mode="demo"', '<body data-mode="native"', 1)
    if '<body data-mode="native"' not in html:
        raise RuntimeError("窗口版本不匹配，请重新生成 Mugi.html")
    win = webview.create_window(
        "麦芽 · Mugi",
        html=html,
        js_api=api,
        width=1120,
        height=740,
        min_size=(405, 365),
        background_color="#8ccad1",
        hidden=hidden,
        zoomable=False,
    )
    api._window = win
    return win


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-relay", action="store_true", help="Leave the PC camera closed")
    parser.add_argument("--self-test", action="store_true", help="Render a hidden UI and exit")
    args = parser.parse_args()
    import webview

    session = Session(capture=not (args.no_relay or args.self_test))
    win = window(session, args.self_test)
    session.start()
    results = []

    def check():
        try:
            for _ in range(90):
                time.sleep(0.15)
                state = win.evaluate_js("document.body.dataset.online || ''")
                if state == "yes":
                    break
            report = win.evaluate_js("""({
               online:document.body.dataset.online, mode:document.body.dataset.mode,
               stage:document.getElementById('world').width,
               actions:document.querySelectorAll('[data-act]').length,
               label:document.title
            })""")
            results.append(report)
            if sys.stdout:
                print(json.dumps(report, ensure_ascii=False), flush=True)
        finally:
            win.destroy()

    try:
        webview.start(check if args.self_test else None, gui="edgechromium", private_mode=True)
    finally:
        session.close()
    if args.self_test and (
        not results
        or results[0].get("online") != "yes"
        or results[0].get("mode") != "native"
        or results[0].get("stage", 0) < 100
        or results[0].get("actions", 0) < 10
    ):
        raise SystemExit(2)


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        if sys.stderr:
            raise
        ctypes.windll.user32.MessageBoxW(None, str(exc)[:450], "麦芽启动失败", 16)
        raise SystemExit(1)

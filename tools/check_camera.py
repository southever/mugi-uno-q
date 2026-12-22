"""Opt-in native smoke check for the FF-Camera. Never logs or writes any camera frames."""

import json
import sys
import time
import traceback
from pathlib import Path

import webview

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from launch import Session, window  # noqa: E402


def check():
    session = Session(capture=False)
    win = window(session, True)
    result = {}

    def until(condition, timeout=15):
        start = time.monotonic()
        while not condition():
            if time.monotonic() - start > timeout:
                raise TimeoutError(session.snapshot.get("vision", {}))
            time.sleep(0.1)

    def run():
        saved = False
        js = win.evaluate_js
        try:
            until(lambda: js("document.body.dataset.online") == "yes")
            start = session.snapshot
            assert start["pet"]["vision"] and start["vision"]["camera"] is None
            assert (
                not start["pet"]["game"]
                and not start["pet"]["focus"]
                and not start["vision"]["direct"]
            )
            saved = True
            session.capture = True
            until(lambda: session.snapshot.get("vision", {}).get("state") == "live", 25)
            js("document.getElementById('camera').click()")
            until(lambda: js("!document.querySelector('#showFeed').hidden"))
            js("document.querySelector('#showFeed').click()")
            until(lambda: js("document.getElementById('feed').naturalWidth>0"))
            result["preview_size"] = js(
                "[document.querySelector('#feed').naturalWidth,document.querySelector('#feed').naturalHeight]"
            )
            result["guide"] = js("!!document.getElementById('aim').offsetWidth")
            assert result["guide"]
            time.sleep(6)
            live = session.snapshot["vision"]
            result["live"] = {k: live[k] for k in ("camera", "state", "gain", "fps", "ms", "delay")}
            result["frames_before_off"] = live["processed"] - start["vision"]["processed"]
            assert result["frames_before_off"] > 0
            js("document.getElementById('privacy').click()")
            until(lambda: session.snapshot["vision"]["state"] == "off")
            until(lambda: session.relay.proc is None)
            until(lambda: js("document.querySelector('#viewer').hidden"))
            off = session.snapshot["vision"]
            time.sleep(2)
            result["off"] = {
                "preview_empty": session.relay.preview() is None
                and js("!document.querySelector('#feed').hasAttribute('src')"),
                "process_released": session.relay.proc is None,
                "capture_stopped": off["received"] == session.snapshot["vision"]["received"],
                "engine_stopped": session.snapshot["vision"]["engine"] == "off",
                "privacy_pose": session.snapshot["mcu"]["pose"] == "privacy",
            }
            assert all(result["off"].values())
            js("document.getElementById('privacy').click()")
            until(lambda: session.snapshot["vision"]["state"] == "live", 35)
            time.sleep(6)
            result["frames_after_on"] = session.snapshot["vision"]["processed"] - off["processed"]
            assert result["frames_after_on"] > 0
            js("document.querySelector('#close').click()")
            assert js(
                "!document.getElementById('panel').open && document.getElementById('feed').hidden"
            )
            result["errors"] = session.snapshot["mcu"]["errors"] - start["mcu"]["errors"]
            assert result["errors"] == 0
            result["passed"] = True
        except Exception:
            traceback.print_exc()
        finally:
            try:
                if saved and session.snapshot.get("pet", {}).get("vision") is False:
                    session.command("vision", True)
            finally:
                win.destroy()

    session.start()
    try:
        webview.start(run, gui="edgechromium", private_mode=True)
    finally:
        session.close()
    result["closed"] = session.relay.proc is None and session.relay.frame is None
    print(json.dumps(result), flush=True)
    assert result.get("passed") and result["closed"]


if __name__ == "__main__":
    check()

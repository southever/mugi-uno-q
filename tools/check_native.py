"""Explicit commissioning test. Moves the pet, temporarily changes LED settings and never opens a PC camera."""

import json
import sys
import time
import traceback
from pathlib import Path

import webview

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from launch import Session, window  # noqa: E402


def test():
    session = Session(capture=False)
    win = window(session, True)
    session.start()
    results = []
    status = []

    def js(s):
        return win.evaluate_js(s)

    def until(check, seconds=5):
        end = time.monotonic() + seconds
        while not check():
            if time.monotonic() > end:
                raise TimeoutError(
                    str(
                        js(
                            "[document.body.dataset.online,document.body.dataset.pose,document.getElementById('toast').textContent]"
                        )
                    )
                )
            time.sleep(0.08)

    def click(selector):
        js("document.querySelector(" + json.dumps(selector) + ").click()")

    def run():
        saved = None
        try:
            until(lambda: js("document.body.dataset.online") == "yes", 16)
            p = session.snapshot["pet"]
            assert not p["focus"] and not session.snapshot["vision"]["direct"]
            saved = p
            assert js("document.body.dataset.mode") == "native"
            assert js("document.getElementById('pixels').dataset.grid.length") == 104
            for name in (
                "pet",
                "fish",
                "yarn",
                "wave",
                "curl",
                "proud",
                "chase",
                "hop",
                "bubble",
                "love",
            ):
                key = "#moves" if name not in {"pet", "fish", "yarn"} else "nav"
                if key == "#moves":
                    click('nav [data-dialog="guide"]')
                start = time.monotonic()
                click(f'{key} [data-act="{name}"]')
                until(
                    lambda: (
                        js("document.body.dataset.pose") == name
                        and session.snapshot["mcu"].get("pose") == name
                    )
                )
                ack = session.snapshot["mcu"]
                assert ack["seq"] == session.snapshot["pet"]["event"] % 256
                results.append([name, round(1000 * (time.monotonic() - start)), ack["pose"]])
                time.sleep(0.12)
            click("#settings")
            click("#color")
            until(lambda: session.snapshot["pet"]["color"] != saved["color"])
            brightness = 2 if saved["brightness"] != 2 else 4
            js(
                "var b=document.querySelector('#brightness'); b.value="
                + str(brightness)
                + "; b.dispatchEvent(new Event('change'));"
            )
            until(lambda: session.snapshot["pet"]["brightness"] == brightness)
            assert max(map(int, session.snapshot["mcu"]["pixels"])) <= brightness
            click("#close")
            click("#compact")
            until(lambda: win.width < 600)
            status.append(["compact", win.width, win.height, bool(win.on_top)])
            click("#compact")
            until(lambda: win.width > 700)
            status.append(["normal", win.width, win.height, bool(win.on_top)])
            click('nav [data-dialog="timerPanel"]')
            click('[data-time="10"]')
            until(lambda: session.snapshot["mcu"].get("pose") == "focus")
            until(lambda: js("document.body.dataset.pose") == "focus")
            click("#timeLeft")
            click('[data-act="cancel"]')
            until(
                lambda: (
                    session.snapshot["pet"]["focus"] == 0
                    and not js("document.querySelector('#panel').open")
                )
            )
            status.append(["demo_cancelled", True])
            # Exercise the live reconnect path without physically detaching USB.
            session.link.close()
            until(lambda: session.snapshot.get("connected") and session.link.port)
            until(lambda: js("document.body.dataset.online") == "yes")
            assert session.relay.proc is None
            assert session.snapshot["mcu"]["errors"] == 0
            status.append(["reconnected", True])
            print(json.dumps(dict(actions=results, checks=status)), flush=True)
        except Exception:
            traceback.print_exc()
            results.clear()
        finally:
            if saved:
                for k in ("color", "brightness"):
                    try:
                        session.command(k, saved[k])
                    except Exception:
                        traceback.print_exc()
                        results.clear()
            win.destroy()

    try:
        webview.start(run, gui="edgechromium", private_mode=True)
    finally:
        session.close()
    return len(results) == 10


if __name__ == "__main__":
    if not test():
        raise SystemExit(1)

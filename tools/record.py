"""Record the actual offline Mugi page on a controlled browser clock. No camera or simulated board."""

import argparse
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
STEP = 40
END = 36560
CLICKS = {
    1960: "#cat",
    4480: "nav [data-act=fish]",
    6680: "#scene",
    7200: "nav [data-act=yarn]",
    11840: "nav [data-dialog=guide]",
    13600: "#moves [data-act=bubble]",
    15600: "#scene",
    17000: "nav [data-act=game]",
    18320: "#target",
    19080: "#target",
    19760: "#target",
    20400: "#target",
    21000: "#target",
    21760: "#round [data-act=leave]",
    22240: "nav [data-dialog=timerPanel]",
    23600: "[data-time='10']",
}


def record(video):
    issues = []
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(
            viewport={"width": 1280, "height": 800}, timezone_id="Asia/Shanghai"
        )
        page.on("pageerror", lambda e: issues.append(str(e)))
        page.add_init_script(
            """let seed=1877; Math.random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)"""
        )
        clock = datetime(2026, 12, 22, 4, 0, tzinfo=timezone.utc)
        page.clock.install(time=clock)
        page.clock.pause_at(clock + timedelta(seconds=8))
        page.goto((DIST / "Mugi.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.clock.run_for(360)
        assert page.locator("#cameraText").inner_text() == "离线预览"
        assert page.locator("body").get_attribute("data-mode") == "demo"
        encoder = None
        target = DIST / "麦芽演示.mp4"
        if video:
            encoder = subprocess.Popen(
                [
                    imageio_ffmpeg.get_ffmpeg_exe(),
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "image2pipe",
                    "-framerate",
                    "25",
                    "-c:v",
                    "png",
                    "-i",
                    "pipe:0",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-preset",
                    "fast",
                    "-crf",
                    "16",
                    "-threads",
                    "4",
                    "-movflags",
                    "+faststart",
                    "-metadata",
                    "title=麦芽 · 离线预览",
                    str(target),
                ],
                stdin=subprocess.PIPE,
            )
        try:
            for ms in range(0, END if video else 3000, STEP):
                if ms + 120 in CLICKS:
                    page.locator(CLICKS[ms + 120]).evaluate(
                        "b=>{if(b.classList.contains('tile'))b.classList.add('pressed')}"
                    )
                if ms in CLICKS:
                    button = page.locator(CLICKS[ms])
                    assert button.is_visible() and button.is_enabled(), (ms, CLICKS[ms])
                    button.evaluate("b=>{b.classList.remove('pressed');b.click()}")
                    print(
                        ms, CLICKS[ms], page.locator("body").get_attribute("data-pose"), flush=True
                    )
                page.clock.run_for(STEP)
                if ms == 2760:
                    page.screenshot(path=DIST / "麦芽预览.png")
                if ms == 21520:
                    assert page.locator("#caught").inner_text() == "5"
                if ms == 34240:
                    assert page.locator("body").get_attribute("data-pose") == "party"
                if encoder:
                    encoder.stdin.write(page.screenshot(type="png"))
        finally:
            if encoder:
                encoder.stdin.close()
                assert encoder.wait(timeout=30) == 0
            browser.close()
        assert not issues, issues
        if video:
            assert imageio_ffmpeg.count_frames_and_secs(str(target))[0] == END // STEP


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", action="store_true")
    record(parser.parse_args().video)

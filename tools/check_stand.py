"""Check the local Three.js viewer, including the paper preview fallback."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "dist/支架"
CACHE = ROOT / ".local/cad"


def verify():
    page_url = (FOLDER / "装配预览.html").as_uri()
    errors = []
    views = []
    CACHE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1320, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request",
            lambda req: (
                errors.append(req.url[:35]) if req.url.startswith(("http://", "https://")) else None
            ),
        )
        page.goto(page_url)
        page.wait_for_timeout(700)
        assert page.locator("#oops").is_hidden()
        page.wait_for_function("document.body.dataset.skin==='ready'")
        page.screenshot(path=FOLDER / "装配图.png")
        samples = json.loads((ROOT / "verification/matrix-samples.json").read_bytes())
        for name, rows in samples.items():
            page.locator("#sample").select_option(name)
            page.wait_for_function("p=>document.body.dataset.pose===p", arg=name)
            first = page.locator("body").get_attribute("data-frame")
            assert int(first) in {row[1] for row in rows}
            page.wait_for_function("n=>document.body.dataset.frame!==n", arg=first)
            assert "实机点阵回放" in page.locator("#played").inner_text()
        page.locator("#sample").select_option("auto")
        for key in ("front", "side", "back", "home", "split", "skin", "light", "home"):
            page.locator("#" + key).click()
            page.mouse.move(0, 0)
            page.wait_for_timeout(400)
            if key == "split":
                page.wait_for_timeout(1200)
                page.screenshot(path=FOLDER / "分解图.png")
            if key in ("side", "back", "front", "skin"):
                page.screenshot(path=CACHE / f"{key}.png")
            if key in ("skin", "light", "home"):
                expected = "false"
                assert (
                    page.locator("#" + ("split" if key == "home" else key)).get_attribute(
                        "aria-pressed"
                    )
                    == expected
                )
            views.append(key)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(300)
        page.screenshot(path=CACHE / "small.png")
        browser.close()
        browser = play.chromium.launch(channel="chrome", headless=True, args=["--disable-webgl"])
        page = browser.new_page()
        page.goto(page_url)
        assert page.locator("#oops").is_visible()
        browser.close()
    assert not errors, errors
    print(json.dumps(dict(views=views, clips=len(samples), fallback=True, errors=errors)))


if __name__ == "__main__":
    verify()

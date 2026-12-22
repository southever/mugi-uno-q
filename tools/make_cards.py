"""Build offline HTML, phone PNGs and a single-page PDF. Decode every export with OpenCV."""

import base64
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/口袋卡"
CACHE = ROOT / ".local/cards"
sys.path.insert(0, str(ROOT / "pet/python"))
from cards import CARDS, MULTIPLE, CardReader, dictionary  # noqa: E402

COLORS = ("#ffc4a4", "#ffafb6", "#ffda6e", "#b4e4e1", "#a5d6f0", "#cbe792")
FONT = (
    ROOT
    / "node_modules/@fontsource/fusion-pixel-12px-proportional-sc/files/fusion-pixel-12px-proportional-sc-latin-400-normal.woff2"
)


def svg(rows, inks, size, classname):
    # One closed SVG path per ink keeps the marker crisp at any print scale.
    width = max(len(row) for row in rows)
    dx, dy = (size - width) // 2, (size - len(rows)) // 2
    layers = {}
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key in inks:
                layers.setdefault(inks[key], []).append(f"M{x + dx} {y + dy}h1v1h-1Z")
    parts = [
        f'<svg class="{classname}" aria-hidden="true" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg">'
    ]
    for color, path in layers.items():
        parts.append(f'<path fill="{color}" d="{"".join(path)}"/>')
    return "".join(parts) + "</svg>"


def make():
    CACHE.mkdir(parents=True, exist_ok=True)
    (OUT / "手机图片").mkdir(parents=True, exist_ok=True)
    icons, inks = json.loads(
        subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                'import {icons,inks} from "./web/symbols.js";console.log(JSON.stringify([icons,inks]))',
            ],
            cwd=ROOT,
        )
    )

    def sprite(key):
        return svg(icons[key].split("/"), inks, 16, "symbol")

    parts = []
    for i, (code, (_, name, icon)) in enumerate(CARDS.items()):
        cells = cv2.aruco.generateImageMarker(dictionary(), code, 7)
        marker = svg(cells.tolist(), {0: "#000000"}, 9, "marker")
        cls = "on" if i == 0 else ""
        parts.append(
            f'<article class="{cls}" style="--tone:{COLORS[i]}"><h2>{sprite(icon)}{name}</h2>{marker}</article>'
        )
    html = (ROOT / "web/cards.html").read_text(encoding="utf8")
    html = (
        html.replace("{{CARDS}}", "".join(parts))
        .replace("{{SPROUT}}", sprite("sprout"))
        .replace("{{FONT}}", base64.b64encode(FONT.read_bytes()).decode())
    )
    page = OUT / "随身卡.html"
    page.write_text(html, encoding="utf8")
    pdf = OUT / "麦芽口袋卡.pdf"
    reader = CardReader()
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome", headless=True)
        tab = browser.new_page(viewport={"width": 700, "height": 1060}, device_scale_factor=2)
        tab.goto(page.as_uri())
        tab.evaluate("document.fonts.ready")
        for i, (code, (_action, name, _icon)) in enumerate(CARDS.items(), 1):
            shot = tab.locator("article.on").screenshot(
                path=OUT / "手机图片" / f"{i:02d} {name}.png"
            )
            img = cv2.imdecode(np.frombuffer(shot, np.uint8), cv2.IMREAD_COLOR)
            assert reader.read(img) == code
            tab.locator("#next").click()
        tab.set_viewport_size({"width": 390, "height": 810})
        tab.keyboard.press("ArrowLeft")
        assert "提前结束" in tab.locator("article.on").inner_text()
        tab.screenshot(path=CACHE / "phone.png")
        tab.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
        browser.close()
    with pymupdf.open(pdf) as doc:
        assert len(doc) == 1
        page = doc[0]
        assert abs(page.rect.width - 595) < 2 and abs(page.rect.height - 842) < 2
        raster = page.get_pixmap(dpi=152, alpha=False)
        image = np.frombuffer(raster.samples, np.uint8).reshape(raster.height, raster.width, 3)
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        assert reader.read(image) == MULTIPLE
        small = cv2.resize(image, None, fx=0.55, fy=0.55, interpolation=cv2.INTER_AREA)
        (CACHE / "a4.png").write_bytes(cv2.imencode(".png", small)[1].tobytes())
        for i, code in enumerate(CARDS):
            crop = sheet_card(image, i)
            assert reader.read(crop) == code
            (CACHE / f"paper-{code}.png").write_bytes(cv2.imencode(".png", crop)[1].tobytes())
    print("6/6 phone cards, 6/6 printed card rasters. Full sheet suppressed.")


def sheet_card(image, i):
    def px(mm):
        return round(mm * 152 / 25.4)

    left = 11 + (i % 2) * 96
    top = 24 + (i // 2) * 86
    return image[px(top) : px(top + 83), px(left) : px(left + 92)]


if __name__ == "__main__":
    make()

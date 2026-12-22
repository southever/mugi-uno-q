"""The front decal and the mechanical registration sheet use the very same CAD outlines."""

import os
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from shapely import LineString, Point, Polygon, box
from shapely.affinity import scale
from stand import (
    BOARD,
    FACE,
    HOLES,
    LIGHT_CENTER,
    MOUNT_BORE,
    OUT,
    OX,
    OY,
    RGB,
    SCREEN_Y,
    openings,
    profile,
    rounded,
)

INK = "#4c3239"
FUR = "#ffaf4c"
SUN = "#ffd77e"
MID = "#f78a40"
RUST = "#d36c37"
CREAM = "#fff4d9"
PINK = "#ff9584"
TEAL = "#218983"


def oval(x, y, w, h):
    return scale(Point(x, y).buffer(1, quad_segs=12), w, h, origin=(x, y))


def stroke(pts, w=1.5):
    return LineString(pts).buffer(w * 0.5, quad_segs=4)


def cutshape():
    face = FACE
    for p in openings() + [Point(x, y).buffer(MOUNT_BORE / 2, quad_segs=18) for x, y in HOLES]:
        face = face.difference(p)
    return face


def art():
    layers = []

    def fill(poly, color):
        layers.append((poly, color))

    fill(FACE, FUR)
    fill(box(-59, 0, 59, 51), MID)
    fill(oval(-7, 64, 60, 33), SUN)
    fill(oval(0, 57, 55, 36), FUR)
    fill(oval(0, 45, 45, 19), MID)
    # Chest, paws and their stitched cuffs.
    fill(oval(0, 6, 25, 28), CREAM)
    for eye in (-1, 1):

        def pts(v):
            return [(eye * x, y) for x, y in v]

        def poly(v, color):
            fill(Polygon(pts(v)), color)

        poly([(25, 97), (43, 114), (52, 112), (55, 72), (44, 86)], FUR)
        poly([(27, 91), (42, 109), (49, 109), (52, 78), (44, 83)], INK)
        poly([(31, 92), (43, 106), (47, 106), (50, 82), (43, 87)], PINK)
        poly([(36, 93), (44, 102), (46, 90), (43, 92)], "#ffd4b2")
        poly([(36, 77), (43, 78), (55, 76), (55, 71), (41, 74)], RUST)
        poly([(42, 66), (56, 69), (58, 65), (48, 62)], RUST)
        poly([(5, 93), (14, 94), (11, 81), (7, 78)], RUST)
        fill(oval(eye * 23, 6, 15, 13), INK)
        fill(oval(eye * 23, 5, 13.3, 12), CREAM)
        fill(oval(eye * 22, 8, 9, 6), "#fffdee")
        poly([(33, 15), (43, 16), (43, 20), (31, 19)], RUST)
    fill(Polygon([(-3, 97), (3, 97), (2, 80), (0, 75), (-2, 80)]), RUST)
    # Kerchief and bell.
    fill(Polygon([(-39, 32), (37, 32), (34, 24), (4, 12), (-35, 23)]), INK)
    fill(Polygon([(-35, 30), (34, 30), (32, 25), (4, 15), (-33, 24)]), TEAL)
    fill(Polygon([(-32, 29), (32, 29), (30, 27), (-8, 20)]), "#68d5ad")
    for r, col in [(7.8, INK), (6.1, "#f5942d"), (5.1, "#ffcf52")]:
        fill(Point(0, 20).buffer(r), col)
    fill(oval(-2, 22, 2, 1.2), "#fffabe")
    fill(Point(0, 19.8).buffer(1.3), INK)
    # Muzzle, peach cheeks, whiskers and mouth.
    fill(oval(0, 43, 39, 17), INK)
    fill(oval(0, 44.5, 39.5, 17), CREAM)
    fill(oval(0, 55, 19, 17), CREAM)
    for s in (-1, 1):
        fill(oval(s * 31.5, 49, 6.4, 3.5), PINK)
        for i in (-2, 2):
            fill(stroke([(s * 31.5 + i - 1, 48), (s * 31.5 + i + 0.6, 50)], 1.1), "#ffccac")
    fill(Polygon([(-2.6, 36.7), (2.6, 36.7), (0, 33.4)]), INK)
    fill(Polygon([(-1.6, 36.4), (1.6, 36.4), (0, 35.1)]), PINK)
    fill(rounded(0, SCREEN_Y, 42, 31, 6), INK)
    fill(rounded(0, SCREEN_Y, 39, 28, 4.5), "#76ceb1")
    fill(rounded(0, SCREEN_Y, 37.8, 26.8, 3.9), "#24515a")
    # The light above the face corresponds to the two pairs of RGB indicators.
    a, b = LIGHT_CENTER
    fill(rounded(a, b, 11.6, 15.4, 4), INK)
    fill(rounded(a, b, 9.1, 13.1, 3), "#ffdb73")
    for x, y in [(30, 79), (-23, 79), (-31, 73)]:
        fill(stroke([(x - 2, y), (x + 2, y)], 1.3), "#fff6b9")
        fill(stroke([(x, y - 2), (x, y + 2)], 1.3), "#fff6b9")
    # The sprout grows out of the orange silhouette.
    fill(
        Polygon(
            [
                (-23, 115),
                (-22, 101),
                (-5, 96),
                (-4, 93),
                (3, 93),
                (5, 97),
                (23, 100),
                (23, 118),
                (6, 118),
                (1, 108),
                (-10, 117),
            ]
        ),
        INK,
    )
    fill(Polygon([(-17, 110), (-7, 109), (-1, 104), (-1, 99), (-11, 101), (-16, 105)]), "#7fb63f")
    fill(Polygon([(1, 101), (6, 110), (14, 114), (19, 114), (18, 107), (12, 102)]), "#89ca4a")
    fill(stroke([(6, 108), (14, 112)], 1.6), "#ddf68e")
    fill(stroke([(-14, 108), (-9, 107)], 1.4), "#ddf68e")
    fill(FACE.difference(FACE.buffer(-2.1, join_style=2)), INK)
    for m in profile():
        fill(m, INK)
    for x, y in HOLES:
        fill(oval(x, y, 3.2, 3.2), INK)
        fill(oval(x, y, 2.4, 2.4), "#ffdf96")
    mask = cutshape()
    for shape, color in layers:
        if not shape.is_valid:
            raise ValueError(shape.wkt[:160])
        cropped = shape.intersection(mask)
        if cropped.is_empty:
            continue
        if cropped.geom_type == "Polygon":
            yield cropped, color
        else:
            for part in cropped.geoms:
                if part.geom_type == "Polygon":
                    yield part, color


def vector(poly):
    return " ".join(
        "M" + " ".join(f"{x:.3f},{y:.3f}" for x, y in list(ring.coords)[:-1]) + "Z"
        for ring in [poly.exterior, *poly.interiors]
    )


def svg():
    paths = "".join(f'<path fill="{color}" d="{vector(geom)}"/>' for geom, color in art())
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="116mm" height="116mm" viewBox="0 0 116 116">'
        '<g fill-rule="evenodd" transform="translate(58 116) scale(1 -1)">' + paths + "</g></svg>"
    )


def pdfpath(c, poly):
    path = c.beginPath()
    for ring in [poly.exterior, *poly.interiors]:
        pts = list(ring.coords)
        path.moveTo(*pts[0])
        for point in pts[1:]:
            path.lineTo(*point)
        path.close()
    return path


def pdf():
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name, path in [("Body", "Deng.ttf"), ("Head", "Dengb.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / path)))
    path = OUT / "麦芽面贴与孔位图.pdf"
    c = Canvas(str(path), pagesize=A4, invariant=1)
    c.setTitle("麦芽面贴与孔位图")
    c.setAuthor("Mugi")
    c.scale(mm, mm)

    def text(x, y, string, pt=10, bold=False, center=False):
        c.setFillColor(HexColor("#181818"))
        c.setFont("Head" if bold else "Body", pt / mm)
        (c.drawCentredString if center else c.drawString)(x, y, string)

    text(105, 278, "麦芽面贴与孔位图", 18, True, True)
    text(
        105,
        269,
        "用 A4 纸按实际大小打印，关闭适合页面。先量底部的校准线，再裁剪。",
        10.5,
        False,
        True,
    )
    c.saveState()
    c.translate(105, 140)
    for poly, col in art():
        c.setFillColor(HexColor(col))
        c.drawPath(pdfpath(c, poly), stroke=0, fill=1, fillMode=0)
    c.setLineWidth(0.14)
    c.setStrokeColor(HexColor("#301e2a"))
    c.drawPath(pdfpath(c, cutshape()), stroke=1, fill=0)
    c.restoreState()
    text(105, 130, "沿外边缘裁下，挖空脸部点阵窗、右上灯窗和四个螺丝孔。", 10.5, False, True)
    text(
        105,
        124,
        "先将面贴对齐打印件的孔位，再粘到正面。底部的两片插舌不用包覆。",
        10.5,
        False,
        True,
    )
    text(24, 106, "主板孔位核对", 12, True)
    text(24, 99, "从元件面看，USB 接口在左侧。下图按主板外廓对齐，便于装板前核对。")
    c.saveState()
    x0, y0 = 28, 35
    c.translate(x0, y0)
    c.setStrokeColor(HexColor("#202020"))
    c.setLineWidth(0.20)
    c.rect(0, 0, *BOARD["pcb"][:2])
    for x, y in BOARD["holes"]:
        c.circle(x, y, BOARD["bore"] / 2)
        c.line(x - 2.5, y, x + 2.5, y)
        c.line(x, y - 2.5, x, y + 2.5)
    c.rect(-0.52, 33.39, 7.89, 8.94)
    for x, y in RGB:
        c.circle(x - OX, y - OY, 0.55)
    c.setLineWidth(0.15)
    for i in range(8):
        for j in range(13):
            x, y = BOARD["matrix_extremes"][0]
            x += j * 2.1
            y -= i * 2
            if i * 13 + j == 90:
                x, y = BOARD["ipc_exception"]["D27091"]
            c.circle(x, y, 0.51)
    c.setStrokeColor(HexColor("#808080"))
    c.setDash(1.3, 0.8)
    for poly in openings():
        c.saveState()
        c.translate(-OX, -OY)
        c.drawPath(pdfpath(c, poly), stroke=1, fill=0)
        c.restoreState()
    c.restoreState()
    for i, line in enumerate(
        [
            "主板外廓为 68.58 × 53.34 毫米。",
            "四个十字标出主板安装孔中心。",
            "虚线标出面板开窗的边缘。",
            "",
            "本图仅供核对朝向与打印比例。",
            "请勿在主板上另行钻孔。",
        ]
    ):
        text(110, 82 - i * 6.4, line, 10)
    c.setLineWidth(0.28)
    c.setStrokeColor(HexColor("#161616"))
    c.line(28, 23, 78, 23)
    c.line(28, 21, 28, 25)
    c.line(78, 21, 78, 25)
    text(84, 21.9, "校准线长 50 毫米", 10, True)
    text(
        105,
        11,
        "主板孔位与灯位据 Arduino UNO Q 官方 CAD 绘制。硬件资料采用 CC BY-SA 4.0 许可。",
        8.5,
        False,
        True,
    )
    c.showPage()
    c.save()
    reader = PdfReader(path)
    page = reader.pages[0]
    assert len(reader.pages) == 1
    assert abs(float(page.mediabox.width) / mm - 210) < 0.001
    assert "主板孔位核对" in page.extract_text()
    print(path)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "face.svg").write_text(svg(), encoding="utf8")
    pdf()

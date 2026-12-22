"""Printable open-backed holder for Mugi on Arduino UNO Q.

Coordinates in mm. Look at the cat from the front, x right, y up, z towards you.
The unrotated LED matrix is used, USB on the left. Run from the project root.
"""

import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
from board import dimensions, reference
from shapely import LineString, Point, Polygon, box

HERE = Path(__file__).resolve().parent
BOARD = json.loads((HERE / "uno_q.json").read_text())
OUT = Path("dist/支架")
TEMP = Path(".local/cad")
TEMP.mkdir(parents=True, exist_ok=True)
# 设计尺寸均为人工近似。孔中心、LED 中心和接口包络来自官方模型。
THICK = 3.2
GAP = 12
POST = 5.6
MOUNT_BORE = 2.4
TAB_X = 26
TAB_W = 14
TAB_H = 9.5
PLAY = 0.30  # one side, not the diameter allowance
TILT = 12.0
BASE_W = 110
BASE_D = 68
BASE_H = 11
ANCHOR = (0.0, -14.0, BASE_H + THICK * math.sin(math.radians(TILT)))
SCREEN_Y = 52.0
WINDOW = (36.0, 25.0)
OX, OY = -BOARD["matrix_center"][0], SCREEN_Y - BOARD["matrix_center"][1]
OZ = -THICK - GAP
HOLES = [(x + OX, y + OY) for x, y in BOARD["holes"]]
RGB = np.array(BOARD["rgb_centers"]) + [OX, OY]
LIGHT_CENTER = tuple((RGB.min(axis=0) + RGB.max(axis=0)) * 0.5)
LIGHT_SIZE = (7.0, 10.8)
# The same silhouette and cut-outs drive the solid, the cutting template and the viewer.
HALF = [
    (39, 0),
    (42, 3),
    (42, 12),
    (39, 18),
    (36, 22),
    (36, 27),
    (45, 31),
    (53, 37),
    (58, 45),
    (58, 61),
    (55, 67),
    (54, 77),
    (53, 99),
    (50, 110),
    (47, 113),
    (42, 113),
    (29, 102),
    (24, 96),
    (14, 97),
    (7, 97),
]
LEAF = [
    (6, 99),
    (13, 100),
    (20, 106),
    (21, 116),
    (13, 116),
    (5, 112),
    (1, 106),
    (-5, 111),
    (-13, 112),
    (-20, 112),
    (-19, 104),
    (-13, 99),
    (-5, 98),
    (-4, 97),
]
OUTLINE = [*HALF, *LEAF, *[(-x, y) for x, y in reversed(HALF)]]
FACE = Polygon(OUTLINE)
assert FACE.is_valid and FACE.area > 8000
END_X, END_Y = LIGHT_CENTER


def rounded(cx, cy, w, h, r):
    return box(cx - w / 2 + r, cy - h / 2 + r, cx + w / 2 - r, cy + h / 2 - r).buffer(
        r, quad_segs=6
    )


def profile():
    # Leave the screw heads clear. Short recesses also work if the paper skin is omitted.
    marks = []
    for side in (-1, 1):
        for pts in [
            [(39, 54), (53, 56)],
            [(39, 50), (53, 47)],
            [(39, 46), (50, 40)],
            [(31, 94), (44, 106), (47, 106), (50, 82)],
            [(7, 93), (10, 83)],
            [(4, 25), (26, 27), (33, 31)],
            [(23, 3), (23, 7)],
            [(28, 3), (28, 7)],
            [(18, 3), (18, 7)],
        ]:
            marks.append(
                LineString([(side * x, y) for x, y in pts]).buffer(0.58, quad_segs=3, join_style=1)
            )
    marks.append(LineString([(0, 93), (0, 79)]).buffer(0.8, quad_segs=4))
    marks.append(LineString([(-6, 105), (-2, 102), (1, 102), (11, 109)]).buffer(0.65, quad_segs=3))
    marks.append(LineString([(-4, 20), (0, 20), (0, 16)]).buffer(0.6, quad_segs=3))
    marks.append(LineString([(1.6, 20), (4, 20)]).buffer(0.6, quad_segs=3))
    marks.append(
        LineString([(-6, 33), (-3, 32), (0, 34), (3, 32), (6, 33)]).buffer(0.6, quad_segs=3)
    )
    return marks


def solid(poly, z, h):
    assert poly.is_valid and not poly.interiors
    return (
        cq.Workplane("XY", origin=(0, 0, z))
        .polyline(list(poly.exterior.coords)[:-1])
        .close()
        .extrude(h)
        .val()
    )


def cylinder(x, y, r, z, h):
    return cq.Solid.makeCylinder(r, h, cq.Vector(x, y, z))


def centered(x, y, w, d, z, h):
    return cq.Solid.makeBox(w, d, h, (x - w / 2, y - d / 2, z))


def mounted(obj):
    return obj.rotate((0, 0, 0), (1, 0, 0), 90 - TILT).translate(ANCHOR)


def openings():
    return [rounded(0, SCREEN_Y, *WINDOW, 3), rounded(*LIGHT_CENTER, *LIGHT_SIZE, 2.2)]


def panel():
    front = solid(FACE, -THICK, THICK)
    bosses = []
    screws = []
    for i, (x, y) in enumerate(HOLES):
        post = cylinder(x, y, POST / 2, OZ, GAP + 0.02)
        if i == 1:
            # Only 2.047 mm separate this centre from a header.
            post = post.cut(centered(x + 4.65, y, 6, 9, OZ - 0.2, GAP + 1))
        bosses.append(post)
        screws.append(cylinder(x, y, MOUNT_BORE / 2, OZ - 0.5, -OZ + 1))
    tongues = [
        centered(side * TAB_X, (-TAB_H + 0.6) / 2, TAB_W, TAB_H + 0.6, -THICK, THICK)
        for side in (-1, 1)
    ]
    front = front.fuse(*bosses, *tongues).clean()
    windows = [solid(poly, -THICK - 1, THICK + 2) for poly in openings()]
    marks = [solid(poly, -0.45, 1) for poly in profile()]
    return front.cut(*screws, *windows, *marks).clean()


def base():
    plate = (
        cq.Workplane("XY")
        .box(BASE_W, BASE_D, BASE_H, centered=(True, True, False))
        .edges("|Z")
        .fillet(12)
        .edges(">Z")
        .fillet(2.0)
        .val()
    )
    slots = [
        mounted(centered(side * TAB_X, 0, TAB_W + 2 * PLAY, 36, -THICK - PLAY, THICK + 2 * PLAY))
        for side in (-1, 1)
    ]
    plate = plate.cut(*slots)
    # Through vents reduce print time. Rounded caps avoid stress at the slot ends.
    for x in (-32, -16, 0, 16, 32):
        hole = (
            cq.Workplane("XY", origin=(x, 15, -1))
            .slot2D(19, 5.5, angle=90)
            .extrude(BASE_H + 2)
            .val()
        )
        plate = plate.cut(hole)
    return plate.clean()


def write_stl(solid_obj, stem):
    name = TEMP / (stem + ".stl")
    cq.exporters.export(solid_obj, str(name), tolerance=0.04, angularTolerance=0.12)
    mesh = trimesh.load_mesh(name)
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent
    assert len(mesh.split()) == 1 and mesh.bounds[0, 2] >= -0.001
    assert abs(solid_obj.Volume() - mesh.volume) / mesh.volume < 0.003
    (OUT / name.name).write_bytes(name.read_bytes())
    return {
        "mm": np.round(mesh.extents, 2).tolist(),
        "triangles": int(len(mesh.faces)),
        "closed": bool(mesh.is_watertight),
        "volume_cm3": round(float(mesh.volume) / 1000, 2),
    }


def validate(front, foot, components):
    assert all(obj.isValid() and len(obj.Solids()) == 1 for obj in (front, foot))
    assert json.loads(json.dumps(dimensions(components))) == BOARD
    # Only evaluate booleans for component bounding boxes that overlap the holder.
    # The PCB touches the four column ends at z=OZ. No overlap is allowed.
    overlaps = []
    covered = []
    win = open_win = openings()[0]
    for idx, obj in enumerate(components):
        part = obj.translate((OX, OY, OZ))
        bb = part.BoundingBox()
        if bb.zmax > OZ + 0.001:
            possible = bb.zmax >= -THICK
            for x, y in HOLES:
                if (
                    x + POST / 2 >= bb.xmin
                    and y + POST / 2 >= bb.ymin
                    and x - POST / 2 <= bb.xmax
                    and y - POST / 2 <= bb.ymax
                ):
                    possible = True
            if possible and part.intersect(front).Volume() > 0.0001:
                overlaps.append(idx)
        if 10 <= idx < 114:
            rect = box(bb.xmin, bb.ymin, bb.xmax, bb.ymax)
            assert win.contains(rect)
            covered.append(win.exterior.distance(rect))
        if 116 <= idx <= 119:
            assert openings()[1].contains(box(bb.xmin, bb.ymin, bb.xmax, bb.ymax))
        assert mounted(part).BoundingBox().zmin > BASE_H
    assert not overlaps, overlaps
    assert len(covered) == 104 and min(covered) > 3.7
    pads = np.array(BOARD["matrix_extremes"]) + [OX, OY]
    extremes = np.vstack([pads, np.array(BOARD["ipc_exception"]["D27091"]) + [OX, OY]])
    assert all(open_win.contains(Point(x, y).buffer(1.25)) for x, y in extremes)
    assert all(FACE.contains(Point(x, y).buffer(POST / 2)) for x, y in HOLES)
    # Artificial cable and rear nut envelopes; user-specific plug thickness is unknown.
    plug = centered(OX - 12, OY + 37.85, 24, 14, OZ + 1.5 - 4, 8)
    assert plug.intersect(front).Volume() < 0.001
    for x, y in HOLES:
        nut = cylinder(x, y, 2.38, OZ - 4.0, 3.0)
        for obj in components[1:5]:
            assert nut.intersect(obj.translate((OX, OY, OZ))).Volume() < 0.0001
    face = mounted(front)
    volume = foot.intersect(face).Volume()
    assert volume < 0.001, volume
    # A plumb line from each centre of volume must reach the base footprint.
    parts = [face, foot, mounted(components[0].translate((OX, OY, OZ)))]
    centroids = [[round(float(v), 2) for v in p.Center().toTuple()] for p in parts]
    assert all(abs(v[0]) < BASE_W / 2 - 12 and abs(v[1]) < BASE_D / 2 - 10 for v in centroids)
    return dict(
        board_solids=len(components),
        open_leds=len(covered),
        min_edge_mm=round(min(covered), 2),
        board_collisions=overlaps,
        base_overlap_mm3=round(volume, 6),
        volume_centres_mm=centroids,
        note="CAD only. No print, assembly, cable load, thermal or optical tests.",
    )


def build():
    OUT.mkdir(exist_ok=True, parents=True)
    components = reference()
    front = panel()
    foot = base()
    print("Checking reference geometry", flush=True)
    test = validate(front, foot, components)
    boxes = []
    for part in components:
        b = part.BoundingBox()
        boxes.append([round(v, 4) for v in [b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax]])
    info = dict(
        parts=boxes,
        anchor=ANCHOR,
        tilt=TILT,
        offset=[OX, OY, OZ],
        holes=HOLES,
        board=BOARD,
        screen=SCREEN_Y,
    )
    (TEMP / "preview.json").write_text(json.dumps(info))
    cq.exporters.export(
        components[0], str(TEMP / "outline.stl"), tolerance=0.04, angularTolerance=0.12
    )
    test["face"] = write_stl(front.rotate((0, 0, 0), (0, 1, 0), 180), "face")
    test["base"] = write_stl(foot, "base")
    assembly = cq.Assembly(name="Mugi")
    assembly.add(mounted(front), name="Face", color=cq.Color(1, 0.59, 0.18))
    assembly.add(foot, name="Base", color=cq.Color(0.15, 0.57, 0.55))
    step = TEMP / "Mugi.step"
    assembly.export(str(step))
    imported = cq.importers.importStep(str(step))
    assert len(imported.solids().vals()) == 2
    (OUT / step.name).write_bytes(step.read_bytes())
    (OUT / "geometry.json").write_text(json.dumps(test, indent=2) + "\n")
    print(json.dumps(test), flush=True)


if __name__ == "__main__":
    build()

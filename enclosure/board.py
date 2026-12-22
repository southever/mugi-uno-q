"""Use the UNO Q mechanical reference and the IPC-D-356 pad centres, in mm.

Hardware by Arduino, CC BY-SA 4.0. Processed geometry for this holder is also
offered under CC BY-SA 4.0. Official CAD archives stay out of the source tree.
"""

import collections
import hashlib
import json
import re
import urllib.request
import zipfile
from pathlib import Path

import cadquery as cq
import numpy as np

CACHE = Path(".local/cad")
SOURCES = {
    "step": (
        "https://docs.arduino.cc/resources/models/ABX00162-step.zip",
        "d8f8e950500d1d718ddaf7af3e86266c93747af66e2aeba69b7a4bd0a53ff10e",
    ),
    "cad": (
        "https://docs.arduino.cc/static/757d9262f8a7b1c02a77636ec1906780/ABX00162-cad-files.zip",
        "82eeb94932157ef5eda4a19acf09f0574927abca154a20f6ec29c68e6b355624",
    ),
}


def source(name, suffix):
    CACHE.mkdir(parents=True, exist_ok=True)
    url, sha256 = SOURCES[name]
    local = CACHE / (name + ".zip")
    if not local.is_file():
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest() != sha256:
            raise RuntimeError("Arduino source revision changed, review its geometry first.")
        local.write_bytes(raw)
    assert hashlib.sha256(local.read_bytes()).hexdigest() == sha256
    with zipfile.ZipFile(local) as zf:
        return zf.read(next(n for n in zf.namelist() if n.endswith(suffix) and "__MACOSX" not in n))


def reference():
    path = CACHE / "reference.stp"
    data = source("step", ".stp")
    path.write_bytes(data)
    raw = cq.importers.importStep(str(path)).solids().vals()
    pcb = max(raw, key=lambda p: p.Volume()).BoundingBox()
    return [shape.translate((-pcb.xmin, -pcb.ymin, -pcb.zmax)) for shape in raw]


def pad_data():
    pads = collections.defaultdict(list)
    holes = []
    for row in source("cad", ".ipc").decode().splitlines():
        match = re.search(r"X([+-]\d+)Y([+-]\d+)X", row)
        if not match:
            continue
        # IPC axes are rotated 90 degrees relative to the STEP (USB on the left).
        y, x = [int(group) / 1000 for group in match.groups()]
        xy = [68.58 - x, y]
        if row.startswith("367") and "D3200U" in row:
            holes.append(xy)
        if row.startswith("327"):
            pads[row[20:26].strip()].append(xy)
    return {k: np.mean(v, axis=0) for k, v in pads.items()}, sorted(holes)


def dimensions(parts):
    pads, holes = pad_data()
    pcb = parts[0]
    top = max([f for f in pcb.Faces() if f.Center().z > -0.1], key=lambda f: f.Area())
    bores = sorted(
        [[w.Center().x, w.Center().y] for w in top.Wires() if abs(w.Length() - 3.2 * np.pi) < 0.03]
    )
    assert len(bores) == len(holes) == 4
    bores.sort(key=lambda h: (round(h[0], 2), round(h[1], 2)))
    np.testing.assert_allclose(holes, bores, atol=0.01)
    matrix = np.array([pads["D" + str(27001 + i)] for i in range(104)])
    dots = np.array([(s.Center().x, s.Center().y) for s in parts[10:114]])
    error = np.linalg.norm(dots[:, None, :] - matrix[None, :, :], axis=2).min(axis=0)
    # In the IPC archive D27091 is displaced by about 0.25 mm from the
    # simplified STEP. Keep both locations, and check the full housing of each LED.
    assert np.flatnonzero(error >= 0.03).tolist() == [90] and error[90] < 0.26
    dio = np.array([pads["D" + str(n)] for n in (27301, 27302, 27401, 27402)])
    np.testing.assert_allclose(matrix.reshape(8, 13, 2)[0, 1] - matrix[0], [2.1, 0], atol=0.001)
    np.testing.assert_allclose(matrix[13] - matrix[0], [0, -2.0], atol=0.001)
    return dict(
        units="mm",
        view="Component side, USB-C to the left. Origin at lower left of board outline.",
        source=SOURCES,
        pcb=[68.58, 53.34, 1],
        holes=np.round(holes, 3).tolist(),
        bore=3.2,
        matrix_center=np.round((matrix.max(axis=0) + matrix.min(axis=0)) / 2, 3).tolist(),
        ipc_exception={"D27091": np.round(matrix[90], 3).tolist()},
        matrix_pitch=[2.1, 2.0],
        matrix_extremes=np.round([matrix[0], matrix[-1]], 3).tolist(),
        rgb_centers=np.round(dio, 3).tolist(),
        led_alignment_error=round(float(error.max()), 4),
    )


if __name__ == "__main__":
    dims = dimensions(reference())
    out = json.dumps(dims, indent=2) + "\n"
    Path("enclosure/uno_q.json").write_text(out, encoding="utf8")
    print({k: v for k, v in dims.items() if k not in ["source", "view"]})

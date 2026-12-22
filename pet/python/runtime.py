"""Offline ARMv8.0 Python used only by vision. Never replace the board Python."""

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE = ROOT / ".cache"


def isolated_env():
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "PIP_CONSTRAINT", "UV_CONSTRAINT")
    }
    env.update(
        HOME=str(CACHE),
        MPLBACKEND="Agg",
        PYTHONNOUSERSITE="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        UV_OFFLINE="1",
        GLOG_minloglevel="2",
        TF_CPP_MIN_LOG_LEVEL="2",
        PYTHONDONTWRITEBYTECODE="1",
        OPENCV_IO_MAX_IMAGE_PIXELS="4194304",
        OPENCV_IO_MAX_IMAGE_WIDTH="4096",
        OPENCV_IO_MAX_IMAGE_HEIGHT="4096",
    )
    return env


def prepare():
    lock = (ASSETS / "runtime.lock.json").read_bytes()
    tag = hashlib.sha256(lock + (ROOT / "python" / "lite_model.py").read_bytes()).hexdigest()
    dest = CACHE / ("vision-" + tag[:12])
    python = dest / "python" / "bin" / "python3.12"
    lite = dest / "hands.task"
    if python.is_file() and lite.is_file() and (dest / "ready").is_file():
        return python, lite
    CACHE.mkdir(exist_ok=True)
    for item in json.loads(lock):
        path = ASSETS / item["file"]
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != item["sha256"]:
                raise RuntimeError("Bad checksum: " + path.name)
    # Only an incomplete staging directory owned by this build can be discarded.
    stage = CACHE / ("setup-" + tag[:12])
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    wheels = ASSETS / "wheels"
    with tarfile.open(wheels / "cpython.tar.gz", "r:gz") as archive:
        archive.extractall(stage, filter="data")
    exe = stage / "python" / "bin" / "python3.12"
    paths = [str(ASSETS / i["file"]) for i in json.loads(lock) if i["file"].endswith(".whl")]
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--python",
            exe,
            "--quiet",
            "--offline",
            "--no-cache",
            "--no-deps",
            *paths,
        ],
        env=isolated_env(),
        check=True,
        timeout=180,
    )
    subprocess.run(
        [
            exe,
            ROOT / "python" / "lite_model.py",
            ASSETS / "models/gesture_recognizer.task",
            stage / "hands.task",
        ],
        env=isolated_env(),
        check=True,
        timeout=90,
    )
    (stage / "ready").write_text(tag)
    if dest.exists():
        shutil.rmtree(dest)
    stage.rename(dest)
    return python, lite

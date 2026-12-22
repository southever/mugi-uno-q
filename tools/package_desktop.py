"""Build a local Windows x64 folder. Uses the existing official platform-tools installation."""

import argparse
import importlib.metadata as meta
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".local"
sys.path.insert(0, str(ROOT / "desktop"))
from board import adb_path  # noqa: E402


def icon(path):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, channel="chrome")
        page = browser.new_page(viewport={"width": 288, "height": 288})
        page.goto((CACHE / "mark.html").as_uri())
        page.screenshot(path=CACHE / "mark.png", omit_background=True)
        browser.close()
    with Image.open(CACHE / "mark.png") as im:
        im.save(
            path, format="ICO", sizes=[(w, w) for w in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)]
        )


def copy_licenses(path, ffmpeg):
    path.mkdir(parents=True, exist_ok=True)
    for package in (
        "pywebview",
        "pythonnet",
        "clr-loader",
        "bottle",
        "proxy-tools",
        "imageio-ffmpeg",
        "cffi",
        "pycparser",
        "typing-extensions",
    ):
        dist = meta.distribution(package)
        for name in dist.files or []:
            if name.name.lower().startswith(("licen", "copying", "notice")):
                file = Path(dist.locate_file(name))
                if file.is_file():
                    shutil.copy2(file, path / (package + "-" + name.name))
    for lib in ["lucide", "kontra", "@fontsource/fusion-pixel-12px-proportional-sc"]:
        shutil.copy2(
            ROOT / "node_modules" / lib / "LICENSE", path / (Path(lib).name + "-LICENSE.txt")
        )
    with (path / "ffmpeg.txt").open("wb") as f:
        subprocess.run([ffmpeg, "-version"], stdout=f, stderr=f, check=True)
        subprocess.run([ffmpeg, "-L"], stdout=f, stderr=f, check=True)
        f.write(
            b"\nhttps://www.gyan.dev/ffmpeg/builds/\nhttps://ffmpeg.org/download.html\nhttps://github.com/imageio/imageio-ffmpeg\n"
        )


def package(output):
    os.chdir(ROOT)
    if os.name != "nt":
        raise SystemExit("Windows x64 is required.")
    subprocess.run(["node", "tools/build.mjs"], check=True)
    sdk = adb_path().parent
    for name in ("adb.exe", "AdbWinApi.dll", "AdbWinUsbApi.dll", "NOTICE.txt", "source.properties"):
        if not (sdk / name).is_file():
            raise FileNotFoundError(sdk / name)
    ffmpeg = Path(imageio_ffmpeg.get_ffmpeg_exe())
    ico = CACHE / "Mugi.ico"
    icon(ico)
    with tempfile.TemporaryDirectory(prefix="bundle-", dir=CACHE) as d:
        temp = Path(d)
        command = [
            sys.executable,
            "-m",
            "PyInstaller",
            "--windowed",
            "--onedir",
            "--name",
            "Mugi",
            "--log-level",
            "WARN",
            "--distpath",
            str(temp / "dist"),
            "--specpath",
            d,
            "--workpath",
            str(temp / "work"),
            "--icon",
            str(ico),
            "--add-data",
            str(ROOT / "dist/Mugi.html") + os.pathsep + "dist",
            "--exclude-module",
            "imageio_ffmpeg",
            "--exclude-module",
            "PIL",
            "--exclude-module",
            "playwright",
            "--exclude-module",
            "numpy",
            "--exclude-module",
            "tkinter",
            str(ROOT / "desktop/launch.py"),
        ]
        subprocess.run(command, check=True)
        built = temp / "dist/Mugi"
        assets = built / "_internal"
        (assets / "platform-tools").mkdir()
        for name in (
            "adb.exe",
            "AdbWinApi.dll",
            "AdbWinUsbApi.dll",
            "NOTICE.txt",
            "source.properties",
        ):
            shutil.copy2(sdk / name, assets / "platform-tools" / name)
        (assets / "capture").mkdir()
        shutil.copy2(ffmpeg, assets / "capture/ffmpeg.exe")
        copy_licenses(assets / "licenses", ffmpeg)
        if output.exists() and any(output.iterdir()) and not (output / "Mugi.exe").exists():
            raise FileExistsError("Choose a new output folder")
        shutil.copytree(built, output, dirs_exist_ok=True)
    print(output / "Mugi.exe")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist/麦芽")
    package(parser.parse_args().output.resolve())

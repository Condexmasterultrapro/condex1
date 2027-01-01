"""Baut auf einem Windows-Rechner (GitHub Actions) Condex.exe aus dem veroeffentlichten ZIP.
Die Schalter entsprechen build.bat. Aufruf: python msi/bauen.py <Zielordner>"""
import importlib.util
import json
import os
import subprocess
import sys
import zipfile

ziel = os.path.abspath(sys.argv[1])
info = json.load(open("version.json", encoding="utf-8"))
zipfile.ZipFile(info["file"]).extractall(ziel)
system = next(os.path.join(o, "") for o, _d, f in os.walk(ziel) if "condex.py" in f and o.endswith("system"))
system = os.path.normpath(system)


def pip(*pakete, pflicht=True):
    ok = subprocess.call([sys.executable, "-m", "pip", "install", "--quiet", *pakete]) == 0
    if pflicht and not ok:
        sys.exit("pip fehlgeschlagen: " + " ".join(pakete))


pip("pyinstaller", "pypdf", "pillow", "psutil", "numpy", "onnxruntime-directml", "tokenizers<1", "pypdfium2",
    "opencv-python-headless")
for name in ("pillow-heif", "pillow-jxl-plugin", "rawpy"):
    pip(name, pflicht=False)
if subprocess.call([sys.executable, "-c", "from PIL import features; assert features.check('avif')"]) != 0:
    pip("pillow-avif-plugin", pflicht=False)

flags = []
for paket in ("onnxruntime", "tokenizers", "pypdfium2", "pypdfium2_raw", "cv2"):
    flags += ["--collect-all", paket]
for modul in ("psutil", "ssl", "uuid", "pillow_heif", "pillow_jxl", "pillow_avif", "rawpy"):
    if importlib.util.find_spec(modul):
        flags += ["--hidden-import", modul]

subprocess.check_call([
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", "--name", "Condex",
    "--icon", os.path.join(system, "assets", "condex.ico"),
    "--add-data", os.path.join(system, "assets") + ";assets",
    "--add-data", os.path.join(system, "fernsteuerung.codepack") + ";.",
    "--distpath", os.path.join(ziel, "dist"), "--workpath", os.path.join(ziel, "work"),
    "--specpath", os.path.join(ziel, "spec"), *flags, os.path.join(system, "condex.py")])

with open(os.environ.get("GITHUB_ENV", os.path.join(ziel, "env.txt")), "a", encoding="utf-8") as f:
    f.write(f"VERSION={info['version']}\nASSETS={os.path.join(system, 'assets')}\nDIST={os.path.join(ziel, 'dist')}\n")

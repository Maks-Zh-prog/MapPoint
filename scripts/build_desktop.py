"""Build and smoke-test an offline desktop folder. Run on the target OS."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--name", "MapPoint", "--onedir", "--windowed", "--noupx",
            "--specpath", "build", "--distpath", "dist"]
    for folder in ("MapPoint/MapPointLocales", "MapPointCore/MapPointLocales", "MapPointDocs"):
        args += ["--add-data", f"{ROOT / folder}:{folder}"]
    for name in ("THIRD_PARTY_NOTICES.md", "LICENSE"):
        args += ["--add-data", f"{ROOT / name}:."]
    for name in ("PySide6-Essentials", "scipy", "numpy", "Pillow", "CairoSVG"):
        args += ["--recursive-copy-metadata", name]
    subprocess.run(args + ["main.py"], cwd=ROOT, check=True)
    target = ROOT / "dist" / "MapPoint"
    exe = target / ("MapPoint.exe" if os.name == "nt" else "MapPoint")
    for item in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(ROOT/item, target/item)
    with tempfile.TemporaryDirectory() as test_dir:
        subprocess.run([str(exe), "--self-test"], cwd=test_dir,
                       env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                       check=True, timeout=90)
    print("Desktop build passed:", exe)


if __name__ == "__main__":
    main()

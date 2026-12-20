import csv
import os
from pathlib import Path

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import cv2
import numpy as np
import skimage

cv2.setNumThreads(1)
ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
CALIB = ["astronaut", "chelsea", "coffee", "brick", "grass", "gravel", "moon", "coins", "motorcycle_left"]


def test_images():
    return {p.stem: cv2.imread(str(p), 0) for p in sorted((ROOT / "data/test").iterdir())}


def calib_images():
    """Parametre ayarı için; test setiyle kesişmez."""
    d = Path(skimage.__file__).parent / "data"
    return {n: cv2.imread(str(d / f"{n}.png"), 0) for n in CALIB}


def rng_for(*key):
    import zlib

    return np.random.default_rng(zlib.crc32(repr(key).encode()))


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b) ** 2)
    return 99.0 if mse == 0 else float(10 * np.log10(255**2 / mse))


def write_csv(name, rows):
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / name, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)

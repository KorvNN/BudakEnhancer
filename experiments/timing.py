"""512x512 tek görüntüde süreler (3 tekrarın ortancası).

data/test/ içinde cameraman ve boat görüntüleri gerekir (repoda yok).
"""
import time

import numpy as np
from bm3d import bm3d

from budak import denoise
from budak.baselines import adaptive_median, inpaint
from budak.noise import gaussian, salt_pepper
from common import cv2, rng_for, test_images, write_csv

cv2.setNumThreads(-1)
rows = []
for image in ("cameraman", "boat"):
    img, rng = test_images()[image], rng_for("timing", image)
    g = gaussian(img, 25, rng)
    sp, mix = salt_pepper(img, 0.3, rng), salt_pepper(g, 0.3, rng)
    RUNS = [
        ("median 3x3", "tuz-biber %30", lambda: cv2.medianBlur(sp, 3)),
        ("adaptive median", "tuz-biber %30", lambda: adaptive_median(sp)),
        ("inpaint", "tuz-biber %30", lambda: inpaint(sp)),
        ("Budak", "tuz-biber %30", lambda: denoise(sp)),
        ("NLM", "sigma=25", lambda: cv2.fastNlMeansDenoising(g, None, h=25)),
        ("BM3D", "sigma=25", lambda: bm3d(g.astype(np.float64), 25)),
        ("Budak", "sigma=25", lambda: denoise(g)),
        ("Budak", "tuz-biber %30 + sigma=25", lambda: denoise(mix)),
    ]
    for name, noise, f in RUNS:
        f()
        t = []
        for _ in range(3):
            a = time.perf_counter()
            out = f()
            t.append(time.perf_counter() - a)
        branches = len(out.nodes) if name == "Budak" else ""
        rows.append(dict(image=image, method=name, noise=noise, seconds=round(sorted(t)[1], 5), branches=branches))
        print(*rows[-1].values(), sep=" | ")
write_csv("timing.csv", rows)

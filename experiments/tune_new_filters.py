"""Yeni dalların gücü: 13 ayar fotoğrafında (test setine dokunmadan) ızgara araması.

Kullanım: tune_new_filters.py   ->  results/tune_new_filters.csv
"""
import numpy as np

from common import calib_images, psnr, rng_for, write_csv
from budak import filters as F
from budak.analysis import analyse, fill_from_healthy
from budak.noise import gaussian, salt_pepper

GRID = {
    **{f"wavelet({k})": F._wavelet(k) for k in (0.5, 0.75, 1.0, 1.25, 1.5)},
    **{f"tv({k})": F._tv(k) for k in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0)},
    **{f"butterworth({a})": F._butterworth(a) for a in (200, 300, 400, 500, 650, 800)},
    **{f"wiener_local({n})": F._wiener_local(n) for n in (3, 5, 7, 9)},
}
REPAIR = {f"adaptive_median(need={k})": F._adaptive_median(need=k) for k in (1, 3, 5)}

rows = []
for name, x in calib_images().items():
    for s in (10, 25, 50):
        y = gaussian(x, s, rng_for(name, "tune", s)).astype(np.float32)
        m = np.zeros(x.shape, bool)
        for k, f in GRID.items():
            rows.append(dict(image=name, kind="gauss", level=s, filter=k, psnr=round(psnr(x, np.clip(f(y, y, m, float(s)), 0, 255)), 3)))
    for p in (0.1, 0.3, 0.7):
        ys = salt_pepper(x, p, rng_for(name, "tune", p))
        mask, _ = analyse(ys)
        fl = fill_from_healthy(ys, ~mask)
        for k, f in REPAIR.items():
            rows.append(dict(image=name, kind="sp", level=p, filter=k, psnr=round(psnr(x, np.clip(f(fl, fl, mask, 0.0), 0, 255)), 3)))
        rows.append(dict(image=name, kind="sp", level=p, filter="fill", psnr=round(psnr(x, fl), 3)))
write_csv("tune_new_filters.csv", rows)

import collections
avg = collections.defaultdict(list)
for r in rows:
    avg[(r["kind"], r["level"], r["filter"])].append(r["psnr"])
for k in sorted(avg):
    print(*k, round(float(np.mean(avg[k])), 2))

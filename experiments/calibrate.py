"""Parametreleri test setinden AYRI görüntülerde denetler."""
import time
from multiprocessing import Pool

from common import calib_images, psnr, rng_for, write_csv
from budak import denoise
from budak.analysis import analyse
from budak.noise import gaussian, salt_pepper

CASES = [("clean", 0, 0)] + [("g", 0, s) for s in (5, 10, 25, 50)] + [("sp", p, 0) for p in (.05, .3, .7, .9)] + [("mix", .1, 15), ("mix", .3, 25)]


def job(a):
    name, img, (kind, p, s) = a
    rng = rng_for("calib", name, kind, p, s)
    y = gaussian(img, s, rng) if s else img
    y = salt_pepper(y, p, rng) if p else y
    t = time.perf_counter()
    r = denoise(y)
    dt = time.perf_counter() - t
    ps = [psnr(img, n.output) for n in r.nodes]
    best = max(range(len(ps)), key=ps.__getitem__)
    no_dct = min((n for n in r.nodes if not any("dct" in q for q in n.path)), key=lambda n: n.score)
    return dict(image=name, p=p, sigma=s, p_hat=round(r.impulse_ratio, 4), sigma_hat=round(r.sigma, 2),
                noisy=round(psnr(img, y), 2), ours=round(psnr(img, r.image), 2),
                single=round(psnr(img, r.single), 2), no_dct=round(psnr(img, no_dct.output), 2), oracle=round(ps[best], 2),
                path=">".join(r.path), oracle_path=">".join(r.nodes[best].path), est=round(r.score, 1),
                mse=round(255**2 / 10 ** (psnr(img, r.image) / 10), 1), sec=round(dt, 1))


if __name__ == "__main__":
    jobs = [(n, im, c) for c in CASES for n, im in calib_images().items()]
    with Pool(8) as pool:
        rows = pool.map(job, jobs, chunksize=1)
    write_csv("calibration.csv", rows)
    for r in rows:
        print(*r.values(), sep=" | ")

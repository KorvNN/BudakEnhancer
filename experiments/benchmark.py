"""Ana deney: gürültü şiddeti, parlaklık, içerik, ablation. Çıktı: results/*.csv

nlm_known ve am+nlm_known gerçek sigma'yı ELDEN alır (bizim layer'a verilmez).
"""
import cv2
from multiprocessing import Pool
from skimage.metrics import structural_similarity

from common import psnr, rng_for, test_images, write_csv
from budak import Config, denoise
from budak.baselines import BASELINES, adaptive_median
from budak.noise import gamma, gaussian, salt_pepper

SEEDS = (0, 1)
CASES = (
    [("clean", 0, 0, 1.0)]
    + [("sp", p, 0, 1.0) for p in (0.05, 0.1, 0.3, 0.5, 0.7, 0.9)]
    + [("gauss", 0, s, 1.0) for s in (10, 15, 25, 50)]
    + [("mixed", 0.1, 15, 1.0), ("mixed", 0.3, 25, 1.0)]
    + [("sp", 0.3, 0, g) for g in (0.5, 2.0)]
    + [("gauss", 0, 25, g) for g in (0.5, 2.0)]
)


def nlm_cv(img, h):
    return cv2.fastNlMeansDenoising(img, None, h=h, templateWindowSize=7, searchWindowSize=21)


def ablations(r, min_gain):
    """Denenen dallardan, daha basit stratejilerin ne seçeceğini çıkarır."""
    by_path = {n.path: n for n in r.nodes}
    root = r.nodes[0]
    ok = lambda n: n is root or n.score < by_path[n.path[:-1]].score - min_gain * abs(by_path[n.path[:-1]].score)
    accepted = {root.path}
    for n in r.nodes[1:]:
        if n.path[:-1] in accepted and ok(n):
            accepted.add(n.path)
    out = {}
    for d in range(3):
        pool = [n for n in r.nodes if n.path in accepted and len(n.path) - len(root.path) <= d]
        out[f"depth{d}"] = min(pool, key=lambda n: n.score)
    cur = root
    while True:  # beam=1: her adımda sadece en iyi çocuk
        kids = [n for n in r.nodes if n.path[:-1] == cur.path and n.path in accepted and n is not cur]
        if not kids:
            break
        cur = min(kids, key=lambda n: n.score)
    out["greedy"] = cur
    return out


def job(a):
    name, base, (kind, p, s, g), seed = a
    img = base if g == 1 else gamma(base, g)
    rng = rng_for(name, kind, p, s, g, seed)
    y = gaussian(img, s, rng) if s else img
    y = salt_pepper(y, p, rng) if p else y

    r = denoise(y)
    outs = {"noisy": y, "ours": r.image}
    outs |= {k: f(y) for k, f in BASELINES.items()}
    if s:
        outs["nlm_known"] = nlm_cv(y, s)
        outs["am+nlm_known"] = nlm_cv(adaptive_median(y), s)
    outs |= {k: n.output for k, n in ablations(r, Config().min_gain).items()}
    true = [psnr(img, n.output) for n in r.nodes]
    best = max(range(len(true)), key=true.__getitem__)
    outs["oracle"] = r.nodes[best].output

    key = dict(image=name, kind=kind, p=p, sigma=s, gamma=g, seed=seed)
    rows = [key | dict(method=m, psnr=round(psnr(img, o), 3),
                       ssim=round(structural_similarity(img, o, data_range=255), 4)) for m, o in outs.items()]
    nodes = [key | dict(path=">".join(n.path), est_mse=round(n.score, 3),
                        true_mse=round(255**2 / 10 ** (t / 10), 3) if t < 99 else 0.0,
                        chosen=int(n.path == r.path)) for n, t in zip(r.nodes, true)]
    info = key | dict(p_hat=round(r.impulse_ratio, 4), sigma_hat=round(r.sigma, 2),
                      path=">".join(r.path), oracle_path=">".join(r.nodes[best].path), nodes=len(r.nodes))
    return rows, nodes, info


if __name__ == "__main__":
    jobs = [(n, im, c, sd) for c in CASES for n, im in test_images().items() for sd in (SEEDS if c[0] != "clean" else (0,))]
    with Pool(8) as pool:
        res = pool.map(job, jobs, chunksize=1)
    write_csv("benchmark.csv", [x for r in res for x in r[0]])
    write_csv("nodes.csv", [x for r in res for x in r[1]])
    write_csv("choices.csv", [r[2] for r in res])

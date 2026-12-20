"""Ana deney: gürültü şiddeti, parlaklık, içerik, ablation.

Kullanım: benchmark.py [test|bsd68|kodak24]   (varsayılan bsd68)
Çıktı: results/<set>/*.csv. Her iş bitince partial.jsonl'a yazılır; yarıda kalırsa
aynı komut kaldığı yerden devam eder.

Rakiplere bilerek avantaj verilir, Budak'a verilmez:
- *_known: gerçek sigma elden verilir.
- *_best: ayarı, temiz orijinale bakılarak her görüntü için en iyi seçilir.
"""
import json
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")  # paralellik görüntü bazında
import cv2
from multiprocessing import Pool, Value

import numpy as np
from bm3d import bm3d
from skimage.metrics import structural_similarity

from common import RESULTS, psnr, rng_for, test_images, write_csv
from budak import Config, denoise
from budak.baselines import BASELINES, adaptive_median, lowpass
from budak.clipping import undo_mean_shift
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


def bm3d_u8(img, sigma):
    return np.clip(np.rint(bm3d(img.astype(np.float64), sigma)), 0, 255).astype(np.uint8)


def best_of(img, candidates):
    return max(candidates, key=lambda c: psnr(img, c))


def finished(node, sigma):
    """Dal çıktısına layer'ın son adımını (kırpma düzeltmesi) uygula."""
    x = undo_mean_shift(node.images[0], sigma) if sigma else node.images[0]
    return np.clip(np.rint(x), 0, 255).astype(np.uint8)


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
    for shape in ("gaussian", "butterworth"):
        outs[f"{shape}_lp_best"] = best_of(img, [lowpass(y, c, shape) for c in (20, 30, 45, 60, 80, 100, 130, 170, 220)])
    if s:
        clean_impulses = adaptive_median(y) if p else y
        outs["nlm_best"] = best_of(img, [nlm_cv(clean_impulses, k * s) for k in (0.6, 0.8, 1.0, 1.2)])
        outs["bm3d_known"] = bm3d_u8(y, s)
        outs["am+bm3d_known"] = bm3d_u8(adaptive_median(y), s)
        outs["nlm_known"] = nlm_cv(y, s)
        outs["am+nlm_known"] = nlm_cv(adaptive_median(y), s)
    outs |= {k: finished(n, r.sigma) for k, n in ablations(r, Config().min_gain).items()}
    true = [psnr(img, finished(n, r.sigma)) for n in r.nodes]
    best = max(range(len(true)), key=true.__getitem__)
    outs["oracle"] = finished(r.nodes[best], r.sigma)

    key = dict(image=name, kind=kind, p=p, sigma=s, gamma=g, seed=seed)
    rows = [key | dict(method=m, psnr=round(psnr(img, o), 3),
                       ssim=round(structural_similarity(img, o, data_range=255), 4)) for m, o in outs.items()]
    nodes = [key | dict(path=">".join(n.path), est_mse=round(n.score, 3),
                        true_mse=round(255**2 / 10 ** (t / 10), 3) if t < 99 else 0.0,
                        chosen=int(n.path == r.path)) for n, t in zip(r.nodes, true)]
    info = key | dict(p_hat=round(r.impulse_ratio, 4), sigma_hat=round(r.sigma, 2),
                      path=">".join(r.path), oracle_path=">".join(r.nodes[best].path), nodes=len(r.nodes))
    return rows, nodes, info


def pin_to_core(counter):
    # BM3D'nin açtığı ek iş parçacıkları kendi çekirdeğinde kalsın, makineyi boğmasın.
    with counter.get_lock():
        core = counter.value
        counter.value += 1
    cores = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cores[core % len(cores)]})


def run(task):
    key, a = task
    return key, job(a)


if __name__ == "__main__":
    dataset = sys.argv[1] if len(sys.argv) > 1 else "bsd68"
    small = dataset == "test"  # az görüntü: 2 tekrar ve parlaklık deneyi de var
    cases = [c for c in CASES if small or c[3] == 1.0]
    tasks = {}
    for c in cases:
        for name, img in test_images(dataset).items():
            for seed in SEEDS if small and c[0] != "clean" else (0,):
                tasks[repr((name, c, seed))] = (name, img, c, seed)

    out = RESULTS / dataset
    out.mkdir(parents=True, exist_ok=True)
    partial = out / "partial.jsonl"
    done = {}
    if partial.exists():
        for line in partial.read_text().splitlines():
            try:
                key, res = json.loads(line)
            except ValueError:  # yarım kalmış son satır
                continue
            done[key] = res
    todo = [(k, a) for k, a in tasks.items() if k not in done]
    print(f"{dataset}: {len(tasks)} iş, {len(tasks) - len(todo)} hazır", flush=True)

    start = time.time()
    workers = max(1, (os.cpu_count() or 2) - 2)
    with Pool(workers, pin_to_core, (Value("i", 0),)) as pool, open(partial, "a") as f:
        for i, (key, res) in enumerate(pool.imap_unordered(run, todo, chunksize=1), 1):
            done[key] = res
            f.write(json.dumps([key, res]) + "\n")
            f.flush()
            if i % 20 == 0 or i == len(todo):
                mins = (time.time() - start) / 60
                print(f"{i}/{len(todo)} bitti, {mins:.1f} dk geçti", flush=True)

    res = [done[k] for k in tasks]
    write_csv(f"{dataset}/benchmark.csv", [x for r in res for x in r[0]])
    write_csv(f"{dataset}/nodes.csv", [x for r in res for x in r[1]])
    write_csv(f"{dataset}/choices.csv", [r[2] for r in res])

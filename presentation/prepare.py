"""Slayt fotoğrafları ve ağaç verisi -> presentation/assets/ (gerçek layer çıktıları)."""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "experiments"))
from budak import denoise
from budak.analysis import analyse, fill_from_healthy
from budak.baselines import adaptive_median
from budak.noise import gaussian, salt_pepper
from common import RESULTS, psnr, rng_for, test_images

OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)
images = test_images("bsd68")


def noisy(name, kind, p, s):
    rng = rng_for(name, kind, p, s, 1.0, 0)
    y = gaussian(images[name], s, rng) if s else images[name]
    return salt_pepper(y, p, rng) if p else y


def u8(x):
    return np.clip(np.rint(x), 0, 255).astype(np.uint8)


def detail(img, z):
    """En çok detay içeren z x z kare."""
    return max(((r, c) for r in range(8, img.shape[0] - z - 8, 8) for c in range(8, img.shape[1] - z - 8, 8)),
               key=lambda q: img[q[0]:q[0] + z, q[1]:q[1] + z].std())


def save(name, im, scale=2):
    cv2.imwrite(str(OUT / f"{name}.png"), cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST))


info = {}

# Problem: iki gürültü, iki filtre
name = "test022"
img = images[name]
r, c = detail(img, 128)
crop = lambda im: im[r:r + 128, c:c + 128]
save("problem_original", crop(img), 4)
for tag, y in (("sp", noisy(name, "sp", .3, 0)), ("gauss", noisy(name, "gauss", 0, 25))):
    for f, out in (("noisy", y), ("median", cv2.medianBlur(y, 3)), ("nlm", cv2.fastNlMeansDenoising(y, None, 25, 7, 21))):
        save(f"problem_{tag}_{f}", crop(out), 4)
        info[f"problem_{tag}_{f}"] = psnr(img, out)

# Onarım: tuz-biber %30
name = "test023"
img, y = images[name], noisy(name, "sp", .3, 0)
res = denoise(y)
root = res.nodes[0].output
r, c = detail(img, 96)
for tag, im in (("noisy", y), ("fill", root), ("refill", res.image), ("original", img)):
    save(f"repair_{tag}", im[r:r + 96, c:c + 96], 5)
    info[f"repair_{tag}"] = psnr(img, im)
info["repair_path"] = res.path

# Ağaç: karışık gürültü
name = "test012"
img, y = images[name], noisy(name, "mixed", .3, 25)
res = denoise(y)
mask, sigma = analyse(y)
info |= dict(sigma=sigma, ratio=float(mask.mean()), tree_noisy=psnr(img, y), tree_final=psnr(img, res.image), tree_path=res.path)
rec = [x for x in csv.DictReader(open(RESULTS / "bsd68/nodes.csv")) if (x["image"], x["kind"], x["p"], x["sigma"]) == (name, "mixed", "0.3", "25")]
assert [">".join(n.path) for n in res.nodes] == [x["path"] for x in rec]
assert max(abs(n.score - float(x["est_mse"])) for n, x in zip(res.nodes, rec)) < 0.01
r, c = detail(img, 80)
tree = []
for i, n in enumerate(res.nodes):
    save(f"node_{i:02d}", n.output[r:r + 80, c:c + 80], 3)
    tree.append(dict(id=i, path=n.path, score=n.score, true=float(np.mean((n.output.astype(float) - img) ** 2)), psnr=psnr(img, n.output)))
for tag, im in (("original", img), ("noisy", y), ("final", res.image)):
    save(f"tree_{tag}", im)
    save(f"node_{tag}", im[r:r + 80, c:c + 80], 5)
m = np.full((*mask.shape, 3), 255, np.uint8)
m[...] = cv2.cvtColor(y, cv2.COLOR_GRAY2BGR)
m[mask] = (30, 138, 224)  # BGR: turuncu
z = slice(r, r + 80), slice(c, c + 80)
save("analyse_mask", m[z], 5)
save("analyse_noisy", y[z], 5)
from bm3d import bm3d
am = u8(bm3d(adaptive_median(y).astype(np.float64), 25))
save("node_rival", am[r:r + 80, c:c + 80], 5)
info["tree_rival"] = psnr(img, am)

bench = {}
for x in csv.DictReader(open(RESULTS / "bsd68/benchmark.csv")):
    bench.setdefault(f'{x["p"]}|{x["sigma"]}', {}).setdefault(x["method"], {})[x["image"]] = float(x["psnr"])
avg = {k: {m: float(np.mean(list(v.values()))) for m, v in b.items()} for k, b in bench.items()}
wins = {k: {m: sum(b["ours"][i] > v[i] for i in v) for m, v in b.items()} for k, b in bench.items()}
(OUT / "data.json").write_text(json.dumps(dict(info=info, tree=tree, avg=avg, wins=wins), indent=1))
print(json.dumps(info, indent=1))
print("seçilen dal adımları", [(t["path"][-1], round(t["score"], 1), round(t["psnr"], 2)) for t in tree if res.path[:len(t["path"])] == tuple(t["path"])])

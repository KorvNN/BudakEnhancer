"""results/<set>/benchmark.csv -> results/<set>/summary.md (ortalama PSNR ve SSIM, en iyi rakipler)."""
import csv
import sys
from collections import defaultdict

from common import RESULTS

# ours_blended: denenip çıkarılan "en iyi 5 dalı karıştır" adımı
OURS = {"ours", "ours_blended", "depth0", "depth1", "depth2", "greedy", "oracle", "noisy"}
KEYS = ("kind", "p", "sigma", "gamma")


def load(dataset):
    d = defaultdict(lambda: defaultdict(list))
    with open(RESULTS / dataset / "benchmark.csv") as f:
        for r in csv.DictReader(f):
            d[tuple(r[k] for k in KEYS)][r["method"]].append((float(r["psnr"]), float(r["ssim"]), r["image"]))
    return d


def mean(rows, i):
    return sum(r[i] for r in rows) / len(rows)


def label(key):
    kind, p, s, g = key
    parts = ([f"tuz-biber %{float(p) * 100:.0f}"] if float(p) else []) + ([f"σ={s}"] if float(s) else [])
    return (" + ".join(parts) or "temiz") + {"1.0": "", "0.5": " (aydınlık)", "2.0": " (karanlık)"}[g]


if __name__ == "__main__":
    dataset = sys.argv[1] if len(sys.argv) > 1 else "bsd68"
    lines = []
    for i, metric, fmt in ((0, "PSNR (dB)", "{:.2f}"), (1, "SSIM", "{:.3f}")):
        lines += [f"## {metric}", "", "| Gürültü | Gürültülü | Budak | 1. rakip | 2. rakip | Budak 1. rakibi kaç denemede geçti |", "|---|---|---|---|---|---|"]
        for key, methods in load(dataset).items():
            rivals = sorted((m for m in methods if m not in OURS), key=lambda m: -mean(methods[m], i))
            wins = sum(a[i] > b[i] for a, b in zip(methods["ours"], methods[rivals[0]]))
            cell = lambda m: f"{fmt.format(mean(methods[m], i))} ({m})"
            lines.append(f"| {label(key)} | {fmt.format(mean(methods['noisy'], i))} | **{fmt.format(mean(methods['ours'], i))}** | {cell(rivals[0])} | {cell(rivals[1])} | {wins}/{len(methods['ours'])} |")
        lines.append("")
    (RESULTS / dataset / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))

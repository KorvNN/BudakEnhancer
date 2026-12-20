"""Sunum görselleri: results/bsd68/*.csv -> figures/{tr,en}/*.png (deney tekrarlanmaz)."""
import csv
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from budak import denoise
from budak.baselines import adaptive_median, inpaint
from budak.noise import gaussian, salt_pepper
from common import RESULTS, ROOT, psnr, rng_for, test_images

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
# Renk yönteme bağlıdır, grafiğe göre değişmez.
COLOR = {"ours": "#257de0", "inpaint": "#f47230", "adaptive_median": "#00b894", "median3": "#f2a600",
         "bm3d_known": "#ee7fac", "nlm_best": "#008a17", "butterworth_lp_best": "#6a4ce2"}
NAME = {"ours": "Budak", "inpaint": "Inpainting", "adaptive_median": "Adaptive median", "median3": "Median 3x3",
        "bm3d_known": "BM3D*", "nlm_best": "NLM*", "butterworth_lp_best": "Butterworth*"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 13, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 1, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.major.size": 0, "ytick.major.size": 0, "savefig.dpi": 200, "figure.facecolor": "white",
})


def read(name):
    with open(RESULTS / "bsd68" / name) as f:
        return list(csv.DictReader(f))


BENCH = defaultdict(dict)  # (p, sigma) -> {(yöntem, görüntü): psnr}
for r in read("benchmark.csv"):
    BENCH[float(r["p"]), float(r["sigma"])][r["method"], r["image"]] = float(r["psnr"])
NODES = read("nodes.csv")


def avg(case, method):
    return float(np.mean([v for (m, _), v in BENCH[case].items() if m == method]))


def save(fig, lang, name):
    out = ROOT / "figures" / lang
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.png", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def header(fig, title, sub, y=1.0):
    inch = 1 / fig.get_figheight()
    fig.text(0.0, y + 0.40 * inch, title, fontsize=19, fontweight="bold", ha="left", va="bottom")
    fig.text(0.0, y + 0.10 * inch, sub, fontsize=12.5, color=MUTED, ha="left", va="bottom")


def lines(lang, name, cases, xs, ticks, methods, title, sub, xlabel):
    fig, ax = plt.subplots(figsize=(10, 5.2), layout="constrained")
    for m in reversed(methods):  # Budak en üstte
        ys = [avg(c, m) for c in cases]
        ax.plot(xs, ys, color=COLOR[m], lw=3 if m == "ours" else 2, marker="o", ms=8, mec="white", mew=1.5,
                label=NAME[m], solid_capstyle="round")
    for i in (0, len(xs) - 1):
        y = avg(cases[i], "ours")
        first = i == 0  # ilk nokta solda, son nokta üstte: komşu çizgilere binmesin
        ax.annotate(f"{y:.2f}", (xs[i], y), (-11, 0) if first else (0, 11), textcoords="offset points",
                    ha="right" if first else "center", va="center" if first else "bottom", fontweight="bold")
    ax.set_xticks(xs, ticks)
    ax.grid(axis="x", visible=False)
    ax.margins(x=0.09, y=0.12)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("PSNR (dB)")
    h, l = ax.get_legend_handles_labels()
    ax.legend(h[::-1], l[::-1], frameon=False, loc="upper right", labelcolor=INK)
    header(fig, title, sub)
    save(fig, lang, name)


def selection(lang, t):
    """Seçilen dal, o görüntüde denenen gerçek en iyi daldan kaç dB geride?"""
    groups = [("sp", t("Tuz-biber", "Salt & pepper")), ("gauss", "Gaussian"), ("mixed", t("Karışık", "Mixed"))]
    chosen, typical = [], []
    for kind, _ in groups:
        trees = defaultdict(list)
        for r in NODES:
            if r["kind"] == kind:
                trees[r["image"], r["p"], r["sigma"]].append((float(r["est_mse"]), float(r["true_mse"]), r["chosen"] == "1"))
        loss, rest, rank = [], [], []
        for nodes in trees.values():
            if len(nodes) < 2:  # dal açılmamış, seçim yok
                continue
            filtered = nodes[1:]  # ilk düğüm kök (filtresiz hal), ortalamayı şişirmesin
            best = min(n[1] for n in nodes)
            db = lambda mse: 10 * np.log10(mse / best)
            loss.append(db(next(n[1] for n in nodes if n[2])))
            rest.append(np.mean([db(n[1]) for n in filtered]))
            order = [np.argsort(np.argsort([n[i] for n in nodes])) for i in (0, 1)]
            rank.append(np.corrcoef(*order)[0, 1])
        chosen.append(np.mean(loss))
        typical.append(np.mean(rest))
        print(f"  {kind}: {len(loss)} deneme, seçilen ort {np.mean(loss):.3f} / %95 {np.quantile(loss, .95):.3f} / en kötü {max(loss):.2f} dB, "
              f"rastgele dal {np.mean(rest):.2f} dB, görüntü içi sıra korelasyonu {np.mean(rank):.3f}")
    fig, ax = plt.subplots(figsize=(10, 4.2), layout="constrained")
    ys = np.arange(3)
    for off, vals, color, label in ((-0.17, typical, "#c4c4c4", t("rastgele bir dal seçseydi", "if it picked a random branch")),
                                    (0.17, chosen, COLOR["ours"], t("layer'ın seçtiği dal", "branch the layer picks"))):
        ax.barh(ys + off, vals, height=0.3, color=color, label=label)
        for y, v in zip(ys + off, vals):
            ax.text(v + max(typical) * 0.012, y, f"{v:.2f}", va="center", color=INK)
    ax.set_yticks(ys, [g[1] for g in groups], color=INK)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(t("en iyi daldan kayıp (dB), düşük iyi", "loss against the best branch (dB), lower is better"))
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False, labelcolor=INK)
    header(fig, t("Orijinali görmeden neredeyse en iyi dalı seçiyor", "Picks a near-best branch without seeing the original"),
           t("BSD68 ortalaması. En iyi dal, orijinale bakılarak sonradan bulundu.", "BSD68 average. The best branch was found afterwards using the original."))
    save(fig, lang, "3_dal_secimi")


def steps(lang, t):
    noisy, f1, f2, f3 = t("Gürültülü", "Noisy"), t("1 filtre", "1 filter"), t("2 filtre", "2 filters"), t("3 filtre", "3 filters")
    fill, refill = t("Komşudan doldurma", "Fill from neighbours"), t("+ 25 tur tekrar işleme", "+ 25 refinement rounds")
    panels = [(t("Tuz-biber %30", "Salt & pepper 30%"), (0.3, 0), [(noisy, "noisy"), (fill, "depth0"), (refill, "ours")]),
              ("Gaussian σ=25", (0, 25), [(noisy, "noisy"), (f1, "depth1"), (f2, "depth2"), (f3, "ours")]),
              (t("Tuz-biber %30 + σ=25", "Salt & pepper 30% + σ=25"), (0.3, 25),
               [(noisy, "noisy"), (fill, "depth0"), (f1, "depth1"), (f2, "depth2"), (f3, "ours")])]
    fig, axes = plt.subplots(3, 1, figsize=(10, 7), layout="constrained", sharex=True,
                             gridspec_kw={"height_ratios": [len(p[2]) for p in panels]})
    for ax, (title, case, bars) in zip(axes, panels):
        vals = [avg(case, m) for _, m in bars]
        ys = range(len(bars))
        ax.barh(ys, vals, height=0.56, color=["#c4c4c4"] + [COLOR["ours"]] * (len(bars) - 1))
        for y, v in zip(ys, vals):
            ax.text(v + 0.35, y, f"{v:.2f}", va="center", color=INK)
        ax.set_yticks(ys, [b[0] for b in bars], color=INK)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        ax.spines["bottom"].set_visible(False)
        ax.set_title(title, fontsize=14, loc="left", color=INK)
    axes[-1].set_xlim(0, 38)
    axes[-1].set_xlabel("PSNR (dB)")
    header(fig, t("Her adım ne kazandırıyor?", "What does each step add?"), t("BSD68 ortalaması", "BSD68 average"))
    save(fig, lang, "4_adim_katkisi")


def bm3d_u8(y, s):
    from bm3d import bm3d
    return np.clip(np.rint(bm3d(y.astype(np.float64), s)), 0, 255).astype(np.uint8)


def example_data():
    """Budak - rakip farkı ortancaya en yakın yatay görüntü (en iyi görünen değil)."""
    images = test_images("bsd68")
    out = []
    for kind, p, s, rival, rname, f in (
        ("sp", 0.3, 0, "inpaint", "Inpainting", inpaint),
        ("gauss", 0, 25, "bm3d_known", "BM3D*", lambda y: bm3d_u8(y, 25)),
        ("mixed", 0.3, 25, "am+bm3d_known", "Ad. median + BM3D*", lambda y: bm3d_u8(adaptive_median(y), 25)),
    ):
        b = BENCH[p, s]
        gain = {n: b["ours", n] - b[rival, n] for n in images}
        mid = np.median(list(gain.values()))
        name = min((n for n in images if images[n].shape[1] > images[n].shape[0]), key=lambda n: abs(gain[n] - mid))
        img, rng = images[name], rng_for(name, kind, p, s, 1.0, 0)
        y = gaussian(img, s, rng) if s else img
        y = salt_pepper(y, p, rng) if p else y
        ours, other = denoise(y).image, f(y)
        assert abs(psnr(img, ours) - b["ours", name]) < 0.01 and abs(psnr(img, other) - b[rival, name]) < 0.01
        # Yakınlaştırma: en çok detay (varyans) içeren kare.
        z = 96
        best = max(((r, c) for r in range(8, img.shape[0] - z - 8, 16) for c in range(8, img.shape[1] - z - 8, 16)),
                   key=lambda q: img[q[0]:q[0] + z, q[1]:q[1] + z].std())
        print(f"  {kind}: {name}, fark {gain[name]:+.2f} dB (ortanca {mid:+.2f})")
        out.append((kind, img, y, other, ours, rname, best, z))
    return out


def examples(lang, t, data):
    titles = {"sp": t("Tuz-biber %30", "Salt & pepper 30%"), "gauss": "Gaussian σ=25",
              "mixed": t("Karışık: tuz-biber %30 + σ=25", "Mixed: salt & pepper 30% + σ=25")}
    for i, (kind, img, y, other, ours, rname, (r, c), z) in enumerate(data):
        fig, axes = plt.subplots(2, 4, figsize=(15, 6.4), layout="constrained",
                                 gridspec_kw={"height_ratios": [img.shape[0] / img.shape[1], 1]})
        cols = [(t("Orijinal", "Original"), img), (t("Gürültülü", "Noisy"), y), (rname, other), ("Budak", ours)]
        for ax, zoom, (label, im) in zip(axes[0], axes[1], cols):
            ax.imshow(im, cmap="gray", vmin=0, vmax=255)
            ax.add_patch(plt.Rectangle((c, r), z, z, fill=False, ec="#f47230", lw=2))
            zoom.imshow(im[r:r + z, c:c + z], cmap="gray", vmin=0, vmax=255, interpolation="nearest")
            ax.set_title(label + ("" if im is img else f"  {psnr(img, im):.2f} dB"), fontsize=14, loc="left",
                         color=INK, fontweight="bold" if label == "Budak" else "normal")
            for a in (ax, zoom):
                a.axis("off")
        header(fig, titles[kind], t("Altta: turuncu karenin yakını. Rakiple farkı ortancaya en yakın görüntü seçildi.",
                                    "Bottom: zoom of the orange square. Image with the median gain over the rival."))
        save(fig, lang, f"5_ornek_{i + 1}_{kind}")


if __name__ == "__main__":
    print("örnekler")
    data = example_data()
    for lang in ("tr", "en"):
        t = (lambda tr, en: tr) if lang == "tr" else (lambda tr, en: en)
        print(lang)
        ps = (0.05, 0.1, 0.3, 0.5, 0.7, 0.9)
        lines(lang, "1_tuz_biber", [(p, 0) for p in ps], [100 * p for p in ps], [t(f"%{100 * p:.0f}", f"{100 * p:.0f}%") for p in ps],
              ["ours", "inpaint", "adaptive_median", "median3"],
              t("Tuz-biberde Budak her yoğunlukta önde", "Budak leads at every salt & pepper density"),
              t("BSD68, 68 görüntünün ortalaması. Yüksek iyi.", "BSD68, average of 68 images. Higher is better."),
              t("bozuk piksel oranı", "share of corrupted pixels"))
        ss = (10, 15, 25, 50)
        lines(lang, "2_gaussian", [(0, s) for s in ss], ss, [f"σ={s}" for s in ss],
              ["ours", "bm3d_known", "nlm_best", "butterworth_lp_best"],
              t("Gaussian'da BM3D'ye yakın, diğerlerinin önünde", "On Gaussian noise: close to BM3D, ahead of the rest"),
              t("BSD68 ortalaması. * Gerçek σ ya da en iyi ayar elden verildi, Budak kendisi ölçtü.",
                "BSD68 average. * Given the true σ or the best setting; Budak measures it itself."),
              t("gürültü şiddeti", "noise level"))
        selection(lang, t)
        steps(lang, t)
        examples(lang, t, data)

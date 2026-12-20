"""Gaussian dalları ne zaman açılmalı? Eşikleri ayar setinde (test seti değil) karşılaştırır.

Her kural yalnızca 'sigma kullan' / 'sigma=0 say' kararı verdiği için iki sonucu birer kez
hesaplayıp bütün kuralları bunların üstünde değerlendiririz.
"""
from multiprocessing import Pool

from budak import Config, denoise
from budak.analysis import noise_stats
from budak.noise import gaussian, salt_pepper
from common import calib_images, psnr, rng_for, write_csv

CASES = [(0, 0), (0, 3), (0, 5), (0, 8), (0, 10), (0.05, 0), (0.3, 0), (0.1, 5)]
RULES = [(3, 99), (5, 99), (8, 99), (10, 99)] + [(3, t) for t in (1.15, 1.2, 1.25, 1.3, 1.4)]


def job(a):
    name, img, p, s = a
    rng = rng_for("texture", name, p, s)
    y = gaussian(img, s, rng) if s else img
    y = salt_pepper(y, p, rng) if p else y
    sigma, texture = noise_stats(y, (y > 0) & (y < 255))
    off = psnr(img, denoise(y, Config(min_sigma=1e9)).image)
    on = psnr(img, denoise(y, Config(min_sigma=3, max_texture=99)).image) if sigma >= 3 else off
    return dict(image=name, p=p, sigma=s, sigma_hat=round(sigma, 2), texture=round(texture, 3),
                psnr_on=round(on, 2), psnr_off=round(off, 2))


if __name__ == "__main__":
    jobs = [(n, im, p, s) for p, s in CASES for n, im in calib_images().items()]
    with Pool(8) as pool:
        rows = pool.map(job, jobs, chunksize=1)
    write_csv("tune_texture.csv", rows)
    cap = lambda v: min(v, 50)  # 50 dB üstü farklar gözle görülmez, ortalamayı şişirmesin
    print("min_sigma max_texture | ortalama | " + " ".join(f"{c}" for c in CASES))
    for lo, tex in RULES:
        val = {c: [] for c in CASES}
        for r in rows:
            use = r["sigma_hat"] >= lo and r["texture"] <= tex
            val[r["p"], r["sigma"]].append(cap(r["psnr_on"] if use else r["psnr_off"]))
        means = [sum(v) / len(v) for v in val.values()]
        print(f"{lo:9} {tex:11} | {sum(means) / len(means):.3f} | " + " ".join(f"{m:.2f}" for m in means))
    print("\nkararın fark ettirdiği durumlar")
    for r in rows:
        if abs(r["psnr_on"] - r["psnr_off"]) > 0.3 and (r["texture"] > 1.12):
            print(*r.values())

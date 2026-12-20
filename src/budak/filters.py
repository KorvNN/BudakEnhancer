"""Ağacın dalları. Hepsi float32 çalışır: f(x, y, mask, sigma) -> yeni x

x: zincirin şu anki çıktısı, y: tuz-biberi doldurulmuş gürültülü görüntü (sabit referans),
mask: doldurulan pikseller, sigma: ölçülen Gaussian seviyesi.
"""

import cv2
import numpy as np


def nlm(source, guide, h, noise_var=0.0, patch=7, search=15):
    """Non-Local Means. Benzerlik `guide` üzerinden ölçülür, ortalama `source`tan alınır."""
    r = search // 2
    m = r + patch // 2  # yama, kaydırılmış konumda da görüntü içinde kalsın
    pad = m + r
    rows, cols = source.shape
    src = cv2.copyMakeBorder(source, pad, pad, pad, pad, cv2.BORDER_REFLECT)
    gd = cv2.copyMakeBorder(guide, pad, pad, pad, pad, cv2.BORDER_REFLECT)
    acc, total, best = (np.zeros(source.shape, np.float32) for _ in range(3))

    def add(w, dy, dx):
        values = src[pad + dy : pad + dy + rows, pad + dx : pad + dx + cols]
        cv2.accumulateProduct(values, w, acc)
        cv2.accumulate(w, total)
        cv2.max(best, w, best)

    # w(p, p+d) = w(p+d, p): kaydırmaların yarısını hesaplamak yeter.
    core = gd[r : r + rows + 2 * m, r : r + cols + 2 * m]
    for dy in range(0, r + 1):
        for dx in range(-r, r + 1):
            if dy == 0 and dx <= 0:
                continue
            moved = gd[r + dy : r + dy + rows + 2 * m, r + dx : r + dx + cols + 2 * m]
            diff = cv2.subtract(core, moved)
            d2 = cv2.sqrBoxFilter(diff, cv2.CV_32F, (patch, patch))
            w = cv2.exp(cv2.min((2 * noise_var - d2) / (h * h), 0))
            add(w[m : m + rows, m : m + cols].copy(), dy, dx)
            add(w[m - dy : m - dy + rows, m - dx : m - dx + cols].copy(), -dy, -dx)
    best = np.maximum(best, 1e-6)  # merkez piksel: en iyi komşunun ağırlığını alır
    return (acc + best * source) / (total + best)


def _nlm(k):
    return lambda x, y, m, s: nlm(x, x, k * s, s * s)


def _nlm_guided(k):
    # İkinci tur: benzerliği temizlenmiş x'ten ölç, ama ORİJİNAL gürültülü y'yi ortala.
    return lambda x, y, m, s: nlm(y, x, k * s)


def _bilateral(k):
    return lambda x, y, m, s: cv2.bilateralFilter(x, 7, k * s, 2.0)


def _gaussian(std):
    return lambda x, y, m, s: cv2.GaussianBlur(x, (0, 0), std)


def _detail(alpha):
    # Silinen kısmın (y - x) yumuşatılmış hali: rastgele gürültü söner, yapı kalır.
    return lambda x, y, m, s: x + alpha * cv2.GaussianBlur(y - x, (0, 0), 1.0)


def _flat_smooth(x, y, m, s):
    # Sadece düz bölgeleri yumuşat.
    mean = cv2.blur(x, (7, 7))
    var = np.maximum(cv2.blur(x * x, (7, 7)) - mean * mean, 0)
    flat = cv2.exp(-var / (0.5 * s) ** 2)
    return x + flat * (cv2.GaussianBlur(x, (0, 0), 1.0) - x)


def _smooth_filled(kind):
    # Switching filtrenin yan etkisi: sadece doldurulan pikselleri düzelt.
    def f(x, y, m, s):
        if kind == "median":
            new = cv2.medianBlur(x, 3)
        else:
            new = cv2.bilateralFilter(x, 5, 25, 1.2)
        return np.where(m, new, x)

    return f


GAUSS_FIRST = {
    "nlm(0.4)": _nlm(0.4),
    "nlm(0.6)": _nlm(0.6),
    "nlm(0.8)": _nlm(0.8),
    "bilateral": _bilateral(2.5),
    "gaussian": _gaussian(0.8),
}
GAUSS_NEXT = {
    "nlm_guided(0.3)": _nlm_guided(0.3),
    "nlm_guided(0.5)": _nlm_guided(0.5),
    "detail(0.3)": _detail(0.3),
    "detail(0.6)": _detail(0.6),
    "flat_smooth": _flat_smooth,
}
IMPULSE_NEXT = {
    "filled_median": _smooth_filled("median"),
    "filled_bilateral": _smooth_filled("bilateral"),
}
ALL = GAUSS_FIRST | GAUSS_NEXT | IMPULSE_NEXT

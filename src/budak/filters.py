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


def _dct_basis(n=8):
    k, x = np.mgrid[0:n, 0:n]
    basis = np.cos(np.pi * (2 * x + 1) * k / (2 * n)) * np.sqrt(2 / n)
    basis[0] /= np.sqrt(2)
    return basis.astype(np.float32)


def dct_filter(source, gain, n=8):
    """Her pikselde n x n DCT: frekans katsayılarını `gain` ile ölçekle, örtüşen blokları ortala.

    gain(c, u, v): (u, v) frekansının katsayı haritası için 0-1 arası çarpan.
    Az katsayı tutan (düz) bloklara daha çok ağırlık verilir.
    """
    basis = _dct_basis(n)
    pad = n
    src = cv2.copyMakeBorder(source, pad, pad, pad, pad, cv2.BORDER_REFLECT)
    fwd, inv = (n // 2, n // 2), (n - 1 - n // 2, n - 1 - n // 2)
    kept, energy = [], np.zeros_like(src)
    for u in range(n):
        for v in range(n):
            c = cv2.sepFilter2D(src, cv2.CV_32F, basis[v], basis[u], anchor=fwd)
            g = gain(c, u, v)
            kept.append(cv2.multiply(c, g))
            cv2.accumulateSquare(g, energy)
    weight = 1 / np.maximum(energy, 1)
    out = np.zeros_like(src)
    for i, c in enumerate(kept):
        u, v = divmod(i, n)
        out += cv2.sepFilter2D(c * weight, cv2.CV_32F, basis[v][::-1], basis[u][::-1], anchor=inv)
    norm = cv2.boxFilter(weight, cv2.CV_32F, (n, n), anchor=inv, normalize=False)
    return (out / norm)[pad:-pad, pad:-pad]


def _soft_gain(t):
    # Küçük katsayı gürültü, büyük katsayı detay. Geçiş Butterworth gibi yumuşak:
    # sert eşik türevsiz olduğu için SURE puanını yanıltır.
    def gain(c, u, v):
        if u == v == 0:
            return np.ones_like(c)
        r2 = cv2.multiply(c, c, scale=1 / t**2)
        r4 = cv2.multiply(r2, r2)
        return cv2.divide(r4, r4 + 1)

    return gain


def _dct(k):
    return lambda x, y, m, s: dct_filter(x, _soft_gain(k * s))


def _refill_dct(start, rounds, stop=2.0):
    """Bozuk pikselleri tekrar tekrar tahmin et: DCT ile temizle, sadece maskedekileri güncelle.

    Eşik her turda düşer: önce kaba yapı, sonra ince detay oturur. Sağlam piksel değişmez.
    """

    def f(x, y, m, s):
        for t in np.geomspace(start, stop, rounds):
            x = np.where(m, dct_filter(x, _soft_gain(max(float(t), 2.5 * s))), x)
        return x

    return f


def _dct_wiener(x, y, m, s):
    # İkinci tur: temizlenmiş x'in spektrumu sinyal tahmini, filtre ORİJİNAL gürültülü y'ye uygulanır.
    basis, n = _dct_basis(), 8
    pilot = cv2.copyMakeBorder(x, n, n, n, n, cv2.BORDER_REFLECT)

    def gain(c, u, v):
        p2 = cv2.sepFilter2D(pilot, cv2.CV_32F, basis[v], basis[u], anchor=(n // 2, n // 2))
        p2 = cv2.multiply(p2, p2)
        return cv2.divide(p2, p2 + s * s)

    return dct_filter(y, gain)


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


def _wavelet(k):
    # Dalgacık katsayılarını yumuşak eşikle küçült (BayesShrink). Sert eşik SURE'u yanıltır.
    from skimage.restoration import denoise_wavelet

    return lambda x, y, m, s: 255 * denoise_wavelet(x / 255, sigma=k * s / 255, wavelet="db2", mode="soft",
                                                    method="BayesShrink", rescale_sigma=False).astype(np.float32)


def _tv(k):
    # Total variation (Chambolle, 2004): düz bölgeleri düzler, kenarı korur.
    from skimage.restoration import denoise_tv_chambolle

    return lambda x, y, m, s: 255 * denoise_tv_chambolle(x / 255, weight=k * s / 255).astype(np.float32)


def _butterworth(a, order=2):
    # Frekans alanında Butterworth alçak geçiren (ders, Week 4-5). Kesme sigma büyüdükçe düşer.
    def f(x, y, m, s):
        pad = 32
        F = np.fft.rfft2(np.pad(x, pad, mode="symmetric"))
        h, w = (n + 2 * pad for n in x.shape)
        d = 512 * np.hypot(np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :])
        cutoff = a / np.sqrt(s)
        out = np.fft.irfft2(F / (1 + (d / cutoff) ** (2 * order)), s=(h, w))
        return out[pad:-pad, pad:-pad].astype(np.float32)

    return f


def _wiener_local(size=5):
    # Uzamsal (yerel) Wiener, Lee 1980: pencere varyansı gürültüden büyükse az, küçükse çok yumuşat.
    def f(x, y, m, s):
        mean = cv2.blur(x, (size, size))
        var = np.maximum(cv2.blur(x * x, (size, size)) - mean * mean, 1e-6)
        gain = np.maximum(var - s * s, 0) / var
        return mean + gain * (x - mean)

    return f


def _adaptive_median(max_size=9, need=3):
    # Adaptive median'ın maskeli hali: her bozuk piksel, en az `need` sağlam komşu bulunan
    # en küçük penceredeki SAĞLAM komşuların medyanıyla değişir. Sağlam piksel değişmez.
    def f(x, y, m, s):
        out = x.copy()
        pending = m.copy()
        r0 = max_size // 2
        vals = np.pad(np.where(m, np.nan, x), r0, constant_values=np.nan)
        for k in range(3, max_size + 1, 2):
            if not pending.any():
                break
            r = k // 2
            win = np.lib.stride_tricks.sliding_window_view(vals[r0 - r : vals.shape[0] - r0 + r, r0 - r : vals.shape[1] - r0 + r], (k, k))
            idx = np.nonzero(pending)
            w = win[idx].reshape(len(idx[0]), -1)
            ok = np.sum(~np.isnan(w), axis=1) >= (need if k < max_size else 1)
            if ok.any():
                out[idx[0][ok], idx[1][ok]] = np.nanmedian(w[ok], axis=1)
                pending[idx[0][ok], idx[1][ok]] = False
        return out

    return f


GAUSS_FIRST = {
    "nlm(0.4)": _nlm(0.4),
    "nlm(0.6)": _nlm(0.6),
    "nlm(0.8)": _nlm(0.8),
    "dct": _dct(2.5),
    "bilateral": _bilateral(2.5),
    "gaussian": _gaussian(0.8),
    "wavelet": _wavelet(1.0),
    "tv": _tv(0.75),
    "butterworth": _butterworth(400.0),
    "wiener_local": _wiener_local(7),
}
GAUSS_NEXT = {
    "nlm_guided(0.3)": _nlm_guided(0.3),
    "nlm_guided(0.5)": _nlm_guided(0.5),
    "dct_wiener": _dct_wiener,
    "detail(0.3)": _detail(0.3),
    "detail(0.6)": _detail(0.6),
    "flat_smooth": _flat_smooth,
}
IMPULSE_NEXT = {
    "refill_dct": _refill_dct(40, 25),
    "filled_median": _smooth_filled("median"),
    "filled_bilateral": _smooth_filled("bilateral"),
    "adapt_median": _adaptive_median(need=1),
}
ALL = GAUSS_FIRST | GAUSS_NEXT | IMPULSE_NEXT

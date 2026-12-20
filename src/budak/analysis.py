"""1. adım: kirliliği analiz et (tuz-biber maskesi ve Gaussian sigma)."""

import cv2
import numpy as np

_LAPLACIAN = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32)
_QUANTILE = 0.10


def fill_from_healthy(img, healthy, min_count=3, max_radius=12, adaptive=True):
    """Sağlam olmayan pikselleri sağlam komşuların uzaklık ağırlıklı ortalamasıyla doldurur.

    Pencere 3x3'ten başlar; en az `min_count` sağlam komşu bulunana kadar büyür.
    Sağlam piksellere dokunulmaz.
    """
    img = img.astype(np.float32)
    weight = healthy.astype(np.float32)
    out = img.copy()
    pending = ~healthy
    for r in range(1, max_radius + 1):
        if not pending.any():
            break
        yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
        kernel = 1.0 / np.maximum(xx**2 + yy**2, 1).astype(np.float32) ** 1.5
        kernel[r, r] = 0
        # Son yarıçapta tek sağlam komşu bile yeter.
        need = min_count if r < max_radius and adaptive else 1
        count = cv2.boxFilter(weight, -1, (2 * r + 1,) * 2, normalize=False, borderType=cv2.BORDER_CONSTANT)
        num = cv2.filter2D(img * weight, -1, kernel, borderType=cv2.BORDER_CONSTANT)
        den = cv2.filter2D(weight, -1, kernel, borderType=cv2.BORDER_CONSTANT)
        ready = pending & (count > need - 0.5)
        out[ready] = num[ready] / den[ready]
        pending &= ~ready
        if not adaptive:
            break
    if pending.any():  # hiç sağlam komşu yok: genel ortalama
        out[pending] = img[healthy].mean() if healthy.any() else 127.5
    return out


def _block_sum(a, size):
    h, w = (s // size * size for s in a.shape)
    return a[:h, :w].reshape(h // size, size, w // size, size).sum(axis=(1, 3), dtype=np.float64)


def estimate_sigma(img, healthy=None):
    """Düz (dokusuz) bloklardan Gaussian sigma tahmini (Laplacian: Immerkaer, 1996).

    Doku Laplacian tepkisini büyütür, bu yüzden en düşük %10'luk dilim kullanılır.
    Yeterli temiz 3x3 komşuluk yoksa (çok yoğun tuz-biber) 0 döner.
    """
    if healthy is None:
        healthy = np.ones(img.shape, bool)
    usable = cv2.erode(healthy.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    resp = np.abs(cv2.filter2D(img.astype(np.float32), -1, _LAPLACIAN)) * usable

    size = 32 if usable.mean() > 0.15 else 64  # az örnek kaldıysa büyük blok
    n = _block_sum(usable, size)
    extreme = _block_sum((~healthy).astype(np.float32), size) / size**2
    # 0/255'te kırpılan bloklarda gürültü olduğundan az görünür; onları dışarıda bırak.
    ok = (n >= 40) & (extreme <= np.median(extreme) + 0.01)
    if ok.sum() < 8:
        return 0.0
    n = n[ok]
    sig = np.sqrt(np.pi / 2) * _block_sum(resp, size)[ok] / n / 6
    # Alt dilim seçmek tahmini aşağı çeker; sapma blok başına ~1/sqrt(n).
    sig /= 1 - 1.28 / np.sqrt(n)
    return float(np.quantile(sig, _QUANTILE))


def _solid_region(value, other):
    """Ağırlıkla tek uç değerden oluşan bölge; kenar ve köşeleri bitişiklikle eklenir."""
    diff = cv2.blur(value.astype(np.float32), (7, 7)) - cv2.blur(other.astype(np.float32), (7, 7))
    region = value & (diff > 0.6)
    for _ in range(3):
        region = value & cv2.dilate(region.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return region


def detect_impulses(img, sigma=0.0, threshold=20.0):
    """Tuz-biber maskesi.

    Aday: değeri 0 ya da 255 olan piksel. Şu iki durumda aday SAĞLAM sayılır:
    - komşuluğu ağırlıkla aynı uç değerden oluşuyor (gerçek siyah/beyaz bölge)
    - sağlam komşuların ortalamasına yakın (max(threshold, 3*sigma) içinde)
    """
    black, white = img == 0, img == 255
    cand = black | white
    if not cand.any():
        return cand
    region = _solid_region(black, white) | _solid_region(white, black)
    healthy = ~cand | region
    ref = fill_from_healthy(img, healthy)
    noise = cand & ~region & (np.abs(img - ref) > max(threshold, 3 * sigma))
    return noise if noise.mean() > 5e-4 else np.zeros_like(noise)


def analyse(img, threshold=20.0, min_sigma=3.0):
    """Döndürür: (tuz-biber maskesi, sigma). min_sigma altı Gaussian sayılmaz."""
    cand = (img == 0) | (img == 255)
    sigma = estimate_sigma(img, ~cand)
    sigma = sigma if sigma >= min_sigma else 0.0
    return detect_impulses(img, sigma, threshold), sigma

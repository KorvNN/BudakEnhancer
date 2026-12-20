"""1. adım: kirliliği analiz et (tuz-biber maskesi ve Gaussian sigma)."""

import cv2
import numpy as np

from .clipping import normal_cdf, visible_sigma

_LAPLACIAN = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32)
_SECOND_X = np.array([[1, -2, 1]], np.float32)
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


def noise_stats(img, healthy=None):
    """Düz (dokusuz) bloklardan (sigma, doku oranı). Laplacian yöntemi: Immerkaer, 1996.

    Doku Laplacian tepkisini büyütür, bu yüzden sigma için en düşük %10'luk dilim kullanılır.
    Doku oranı = yatay/dikey ikinci türev / çapraz Laplacian. Bağımsız (beyaz) gürültüde ~1'dir;
    dokuda komşu pikseller ilişkili olduğu için büyür.
    Yeterli temiz 3x3 komşuluk yoksa (çok yoğun tuz-biber) (0, 0) döner.
    """
    if healthy is None:
        healthy = np.ones(img.shape, bool)
    usable = cv2.erode(healthy.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    size = 32 if usable.mean() > 0.15 else 64  # az örnek kaldıysa büyük blok
    n = _block_sum(usable, size)
    extreme = _block_sum((~healthy).astype(np.float32), size) / size**2
    # 0/255'te kırpılan bloklarda gürültü olduğundan az görünür; onları dışarıda bırak.
    ok = (n >= 40) & (extreme <= np.median(extreme) + 0.01)
    if ok.sum() < 8:
        return 0.0, 0.0
    n = n[ok]

    def block_sigma(kernel):
        resp = np.abs(cv2.filter2D(img.astype(np.float32), -1, kernel)) * usable
        return np.sqrt(np.pi / 2) * _block_sum(resp, size)[ok] / n / np.linalg.norm(kernel)

    diag = block_sigma(_LAPLACIAN)
    axis = np.sqrt((block_sigma(_SECOND_X) ** 2 + block_sigma(_SECOND_X.T) ** 2) / 2)
    flat = diag <= np.quantile(diag, 2 * _QUANTILE)
    texture = float(np.median(axis[flat] / np.maximum(diag[flat], 1e-3)))
    # Alt dilim seçmek tahmini aşağı çeker; sapma blok başına ~1/sqrt(n).
    sigma = float(np.quantile(diag / (1 - 1.28 / np.sqrt(n)), _QUANTILE))
    return sigma, texture


def _clipped_sigma(img, healthy, sigma):
    """Kırpılan pikselleri de kullanarak sigma'yı yeniden ölç."""
    usable = cv2.erode(healthy.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    resp = np.abs(cv2.filter2D(img.astype(np.float32), -1, _LAPLACIAN)) * usable
    size = 32 if usable.mean() > 0.15 else 64
    n = _block_sum(usable, size)
    ok = n >= 40
    if ok.sum() < 8:
        return sigma
    n = n[ok]
    mean = _block_sum(img * usable, size)[ok] / n
    seen = np.sqrt(np.pi / 2) * _block_sum(resp, size)[ok] / n / 6 / (1 - 1.28 / np.sqrt(n))
    # Uçlara yakın blokları baştan ele: siyah bölgeler sigma'yı sıfıra çeker.
    good = (mean > 1.5 * sigma) & (mean < 255 - 1.5 * sigma)
    if good.sum() < 8:
        return sigma
    start = sigma
    for _ in range(10):
        ratio = visible_sigma(mean[good], sigma) / sigma
        sigma = max(start, float(np.quantile(seen[good] / ratio, _QUANTILE)))  # kırpma yalnızca azaltır
    return sigma


def _solid_region(value, other):
    """Ağırlıkla tek uç değerden oluşan bölge; kenar ve köşeleri bitişiklikle eklenir."""
    diff = cv2.blur(value.astype(np.float32), (7, 7)) - cv2.blur(other.astype(np.float32), (7, 7))
    region = value & (diff > 0.6)
    for _ in range(3):
        region = value & cv2.dilate(region.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return region


def detect_impulses(img, sigma=0.0, threshold=20.0):
    """Tuz-biber maskesi.

    Aday: değeri 0 ya da 255 olan piksel. Şu durumlarda aday SAĞLAM sayılır:
    - komşuluğu ağırlıkla aynı uç değerden oluşuyor (gerçek siyah/beyaz bölge)
    - sağlam komşuların ortalamasına `threshold`dan yakın
    - Gaussian gürültü varsa: oraya Gaussian'la düşmüş olması tuz-biberden daha olası
    """
    black, white = img == 0, img == 255
    cand = black | white
    if not cand.any():
        return cand
    region = _solid_region(black, white) | _solid_region(white, black)
    healthy = ~cand | region
    ref = fill_from_healthy(img, healthy)
    noise = cand & ~region & (np.abs(img - ref) > threshold)
    if sigma > 0 and noise.any():
        # Uç değere uzaklık d ise Gaussian'ın pikseli oraya itme olasılığı Phi(-d/sigma).
        # Referansın kendisi de biraz gürültülü olduğu için sigma %15 büyütülür.
        by_gauss = normal_cdf(-(np.abs(img - ref)[noise] - 0.5) / (1.15 * sigma))
        p = noise.mean()
        for _ in range(20):  # oranı ve pikselleri birlikte güncelle (EM)
            post = p / 2 / (p / 2 + (1 - p) * by_gauss + 1e-12)
            p = post.sum() / img.size
        noise[noise] = post > 0.5
    return noise if noise.mean() > 5e-4 else np.zeros_like(noise)


def analyse(img, threshold=20.0, min_sigma=3.0, max_texture=1.25):
    """Döndürür: (tuz-biber maskesi, sigma).

    sigma < min_sigma ise ya da ölçülen şey gürültüden çok dokuya benziyorsa sigma 0 sayılır.
    """
    cand = (img == 0) | (img == 255)
    sigma, texture = noise_stats(img, ~cand)
    if sigma < min_sigma or texture > max_texture:
        return detect_impulses(img, 0.0, threshold), 0.0
    mask = detect_impulses(img, sigma, threshold)
    if (cand & ~mask).mean() > 1e-3:  # Gaussian 0/255'te kırpılmış: sigma'yı buna göre düzelt
        sigma = _clipped_sigma(img, ~mask, sigma)
        mask = detect_impulses(img, sigma, threshold)
    return mask, sigma

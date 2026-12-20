"""0-255 kırpmasının Gaussian gürültüye etkisi.

y = kırp(x + gürültü) olduğunda karanlıkta ortalama yukarı, aydınlıkta aşağı kayar ve
gürültü olduğundan az görünür. Buradaki tablolar bu iki etkiyi hesaplar ve geri alır.
"""

import numpy as np

_LEVELS = np.linspace(0, 255, 511)


def normal_cdf(z):
    """Standart normal dağılım fonksiyonu (Zelen & Severo yaklaşımı, hata < 1e-7)."""
    t = 1 / (1 + 0.2316419 * np.abs(z))
    poly = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    tail = _pdf(z) * poly
    return np.where(z < 0, tail, 1 - tail)


def _pdf(z):
    return np.exp(-z * z / 2) / np.sqrt(2 * np.pi)


def _tables(sigma):
    """Gerçek seviye x için kırpılmış gürültülü pikselin (ortalaması, standart sapması)."""
    a, b = -_LEVELS / sigma, (255 - _LEVELS) / sigma
    inside = normal_cdf(b) - normal_cdf(a)
    high = 1 - normal_cdf(b)
    m1 = _LEVELS * inside + sigma * (_pdf(a) - _pdf(b))
    m2 = (_LEVELS**2 + sigma**2) * inside + 2 * _LEVELS * sigma * (_pdf(a) - _pdf(b))
    m2 += sigma**2 * (a * _pdf(a) - b * _pdf(b))
    mean, second = m1 + 255 * high, m2 + 255**2 * high
    return mean, np.sqrt(np.maximum(second - mean**2, 0))


def visible_sigma(mean, sigma):
    """Ortalaması `mean` görünen bir bölgede kırpmadan sonra kalan gürültü şiddeti."""
    m, s = _tables(sigma)
    return np.interp(mean, m, s)


def undo_mean_shift(mean, sigma):
    """Temizlenmiş (ortalama) görüntüden kırpma kaymasını geri al."""
    m, _ = _tables(sigma)
    return np.interp(mean, m, _LEVELS).astype(np.float32)

"""Deneyler için gürültü modelleri (tekrarlanabilir: rng dışarıdan verilir)."""

import numpy as np


def salt_pepper(img, ratio, rng):
    u = rng.random(img.shape)
    out = img.copy()
    out[u < ratio / 2] = 0
    out[(u >= ratio / 2) & (u < ratio)] = 255
    return out


def gaussian(img, sigma, rng):
    noisy = img.astype(np.float64) + rng.normal(0, sigma, img.shape)
    return np.clip(np.rint(noisy), 0, 255).astype(np.uint8)


def gamma(img, g):
    """g > 1 karartır, g < 1 aydınlatır."""
    return np.rint(255 * (img / 255.0) ** g).astype(np.uint8)

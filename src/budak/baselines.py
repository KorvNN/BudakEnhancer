"""Karşılaştırma filtreleri."""

import cv2
import numpy as np


def adaptive_median(img, max_size=9):
    """Klasik adaptive median (Hwang & Haddad, 1995)."""
    out = img.copy()
    pending = np.ones(img.shape, bool)
    for k in range(3, max_size + 1, 2):
        kernel = np.ones((k, k), np.uint8)
        lo, hi = cv2.erode(img, kernel), cv2.dilate(img, kernel)
        med = cv2.medianBlur(img, k)
        ok = pending & (lo < med) & (med < hi)
        keep = (lo < img) & (img < hi)
        out[ok] = np.where(keep, img, med)[ok]
        pending &= ~ok
    out[pending] = med[pending]
    return out


def _nlm_cv(h):
    return lambda im: cv2.fastNlMeansDenoising(im, None, h=h, templateWindowSize=7, searchWindowSize=21)


BASELINES = {
    "mean3": lambda im: cv2.blur(im, (3, 3)),
    "gauss3": lambda im: cv2.GaussianBlur(im, (3, 3), 0),
    "median3": lambda im: cv2.medianBlur(im, 3),
    "median5": lambda im: cv2.medianBlur(im, 5),
    "adaptive_median": adaptive_median,
    "inpaint": lambda im: inpaint(im),
    "bilateral": lambda im: cv2.bilateralFilter(im, 9, 75, 75),
    "nlm_h10": _nlm_cv(10),  # eski projenin ayarı
    "nlm_h25": _nlm_cv(25),  # sigma=25 için elle doğru ayar
}


def lowpass(img, cutoff, kind="gaussian", order=2):
    """Frekans alanında alçak geçiren filtre (ders, Week 4-5). Kenar taşmasın diye ayna dolgu."""
    pad = 32
    f = np.fft.rfft2(np.pad(img.astype(np.float64), pad, mode="symmetric"))
    h, w = (s + 2 * pad for s in img.shape)
    # Uzaklık, 512'lik görüntüdeki frekans hücresi cinsinden.
    d = 512 * np.hypot(np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :])
    if kind == "gaussian":
        H = np.exp(-(d**2) / (2 * cutoff**2))
    else:
        H = 1 / (1 + (d / cutoff) ** (2 * order))
    out = np.fft.irfft2(f * H, s=(h, w))[pad:-pad, pad:-pad]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def inpaint(img):
    """0 ve 255 olan her pikseli bozuk say, komşulardan doldur (Telea, 2004)."""
    return cv2.inpaint(img, ((img == 0) | (img == 255)).astype(np.uint8), 3, cv2.INPAINT_TELEA)

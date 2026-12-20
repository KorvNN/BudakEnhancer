"""2-4. adımlar: dalları dene, orijinali görmeden puanla, en iyi birkaçıyla devam et."""

from dataclasses import dataclass, field

import numpy as np

from . import filters
from .analysis import analyse, fill_from_healthy
from .clipping import undo_mean_shift

ROOT = "switching"


@dataclass(frozen=True)
class Config:
    beam: int = 3  # her seviyede açık tutulan dal
    depth: int = 3  # switching'den sonraki en fazla filtre sayısı
    min_gain: float = 0.01  # çocuğun ebeveynden en az ne kadar iyi olması gerektiği
    threshold: float = 20.0
    min_sigma: float = 3.0
    max_texture: float = 1.25  # üstü doku sayılır (experiments/tune_texture.py)
    clip_shift: bool = True  # sonda kırpmanın parlaklık kaymasını geri al
    holdout: float = 0.05
    seed: int = 0


@dataclass
class Node:
    path: tuple
    score: float  # tahmini MSE, düşük iyi
    images: list = field(repr=False)  # [normal, oynatılmış, saklamalı]

    @property
    def output(self):
        return np.clip(np.rint(self.images[0]), 0, 255).astype(np.uint8)


@dataclass
class Result:
    image: np.ndarray
    path: tuple  # seçilen dal
    score: float
    sigma: float
    impulse_ratio: float
    nodes: list = field(repr=False)  # denenen bütün dallar


class _Scorer:
    """Tahmini MSE = (1-p) * SURE(sağlam) + p * saklama hatası(bozuk)."""

    def __init__(self, noisy, mask, sigma, cfg):
        rng = np.random.default_rng(cfg.seed)
        self.y, self.mask, self.sigma = noisy.astype(np.float32), mask, sigma
        self.p = float(mask.mean())
        healthy = ~mask

        self.masks = [mask]
        bases = [fill_from_healthy(self.y, healthy)]

        self.eps = max(0.1 * sigma, 0.5)
        self.probe = None
        if sigma > 0:
            self.probe = rng.choice(np.array([-1, 1], np.float32), size=noisy.shape)
            bases.append(fill_from_healthy(self.y + self.eps * self.probe, healthy))
            self.masks.append(mask)

        self.hidden = None
        if self.p > 0:
            self.hidden = healthy & (rng.random(noisy.shape) < cfg.holdout)
            if self.hidden.any():
                hidden_mask = mask | self.hidden
                bases.append(fill_from_healthy(self.y, ~hidden_mask))
                self.masks.append(hidden_mask)
            else:
                self.hidden = None
        self.bases = bases

    def __call__(self, images):
        ok, s2 = ~self.mask, self.sigma**2
        score = np.mean((self.y - images[0])[ok] ** 2, dtype=np.float64) if ok.any() else 0.0
        if self.probe is not None:
            div = np.mean((self.probe * (images[1] - images[0]))[ok], dtype=np.float64) / self.eps
            score += 2 * s2 * div - s2
        if self.hidden is not None:
            h = self.hidden
            held = np.mean((self.y - images[-1])[h] ** 2, dtype=np.float64) - s2
            score = (1 - self.p) * score + self.p * held
        return float(score)


def _children(node, scorer):
    used = set(node.path)
    options = {}
    if scorer.p > 0 and node.path == (ROOT,):
        options |= filters.IMPULSE_NEXT
    if scorer.sigma > 0:
        started = used & filters.GAUSS_FIRST.keys()
        options |= filters.GAUSS_NEXT if started else filters.GAUSS_FIRST
    for name, f in options.items():
        if name in used:
            continue
        images = [f(x, y, m, scorer.sigma) for x, y, m in zip(node.images, scorer.bases, scorer.masks)]
        yield Node(node.path + (name,), scorer(images), images)


def denoise(noisy, cfg=Config()):
    """Gri uint8 görüntüyü temizler. Temiz orijinale ihtiyaç duymaz."""
    noisy = np.asarray(noisy)
    if noisy.dtype != np.uint8 or noisy.ndim != 2:
        raise ValueError("2 boyutlu uint8 (gri) görüntü bekleniyor")
    mask, sigma = analyse(noisy, cfg.threshold, cfg.min_sigma, cfg.max_texture)
    if sigma == 0 and not mask.any():
        node = Node((), 0.0, [noisy.astype(np.float32)])
        return Result(noisy.copy(), (), 0.0, 0.0, 0.0, [node])

    scorer = _Scorer(noisy, mask, sigma, cfg)
    root = Node((ROOT,) if mask.any() else (), 0.0, scorer.bases)
    root.score = scorer(root.images)
    nodes, beam, accepted = [root], [root], [root]
    for _ in range(cfg.depth):
        alive = []
        for parent in beam:
            for child in _children(parent, scorer):
                nodes.append(child)
                if child.score < parent.score - cfg.min_gain * abs(parent.score):
                    alive.append(child)
        if not alive:
            break
        accepted += alive
        beam = sorted(alive, key=lambda n: n.score)[: cfg.beam]
    best = min(accepted, key=lambda n: n.score)
    image = best.output
    if sigma > 0 and cfg.clip_shift:
        image = np.clip(np.rint(undo_mean_shift(best.images[0], sigma)), 0, 255).astype(np.uint8)
    return Result(image, best.path, best.score, sigma, float(mask.mean()), nodes)

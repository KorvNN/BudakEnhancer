import cv2
import numpy as np
import pytest

from budak import Config, denoise
from budak.analysis import analyse, fill_from_healthy
from budak.clipping import undo_mean_shift, visible_sigma
from budak.filters import dct_filter, nlm
from budak.noise import gaussian, salt_pepper


@pytest.fixture
def scene():
    img = np.full((192, 192), 120, np.uint8)
    img[:, 96:] = 180
    cv2.circle(img, (60, 60), 30, 60, -1)
    img[150:, :50] = 0  # gerçek siyah bölge
    return img


def mse(a, b):
    return np.mean((a.astype(float) - b) ** 2)


def test_clean_image_is_untouched(scene):
    r = denoise(scene)
    assert r.path == () and np.array_equal(r.image, scene)


def test_black_region_is_not_impulse(scene):
    y = salt_pepper(scene, 0.2, np.random.default_rng(0))
    mask, sigma = analyse(y)
    assert sigma == 0
    assert mask[155:, :40].mean() < 0.15  # sadece beyaz noktalar (~%10)
    assert abs(mask[:140].mean() - 0.2) < 0.02


@pytest.mark.parametrize("s", [10, 25])
def test_sigma_estimate(s):
    y = gaussian(np.full((256, 256), 128, np.uint8), s, np.random.default_rng(1))
    assert analyse(y)[1] == pytest.approx(s, rel=0.08)


def test_impulse_only_changes_detected_pixels(scene):
    y = salt_pepper(scene, 0.3, np.random.default_rng(2))
    mask, _ = analyse(y)
    out = denoise(y).image
    assert np.array_equal(out[~mask], y[~mask])
    assert mse(out, scene) < 0.02 * mse(y, scene)


def test_fill_uses_only_healthy():
    img = np.full((20, 20), 50, np.float32)
    healthy = np.ones((20, 20), bool)
    healthy[5:10, 5:10] = False
    img[~healthy] = 255
    assert np.allclose(fill_from_healthy(img, healthy), 50)


def test_score_tracks_true_error(scene):
    y = gaussian(scene, 20, np.random.default_rng(3))
    r = denoise(y)
    est = [n.score for n in r.nodes]
    true = [mse(n.output, scene) for n in r.nodes]
    assert np.corrcoef(est, true)[0, 1] > 0.95
    assert mse(r.image, scene) < 0.2 * mse(y, scene)


def test_fast_nlm_matches_definition():
    rng = np.random.default_rng(4)
    x = rng.uniform(0, 255, (24, 24)).astype(np.float32)
    h, r, b = 60.0, 2, 1
    g = np.pad(x, 2 * r + b, mode="symmetric")
    o = 2 * r + b
    ref = np.zeros_like(x)
    for i in range(24):
        for j in range(24):
            p = g[o + i - b : o + i + b + 1, o + j - b : o + j + b + 1]
            ws, vs = [], []
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dy or dx:
                        a, c = o + i + dy, o + j + dx
                        q = g[a - b : a + b + 1, c - b : c + b + 1]
                        ws.append(np.exp(-np.mean((p - q) ** 2) / h**2))
                        vs.append(g[a, c])
            ws.append(max(ws)); vs.append(x[i, j])
            ref[i, j] = np.dot(ws, vs) / np.sum(ws)
    assert np.allclose(nlm(x, x, h, patch=3, search=5), ref, atol=0.05)


def test_rejects_color():
    with pytest.raises(ValueError):
        denoise(np.zeros((5, 5, 3), np.uint8))


def test_texture_is_not_noise():
    rng = np.random.default_rng(5)
    tex = cv2.GaussianBlur(rng.normal(0, 60, (256, 256)), (0, 0), 0.8)
    clean = np.clip(128 + tex, 1, 254).astype(np.uint8)
    r = denoise(clean)
    assert r.sigma == 0 and np.array_equal(r.image, clean)
    assert analyse(gaussian(clean, 40, rng))[1] > 30  # gerçek gürültü hâlâ görülüyor


def test_dct_with_unit_gain_is_identity():
    x = np.random.default_rng(6).uniform(0, 255, (40, 50)).astype(np.float32)
    assert np.allclose(dct_filter(x, lambda c, u, v: np.ones_like(c)), x, atol=0.01)


def test_impulses_found_under_gaussian(scene):
    rng = np.random.default_rng(7)
    scene = np.maximum(scene, 60)
    y = salt_pepper(gaussian(scene, 25, rng), 0.3, rng)
    assert analyse(y)[0].mean() == pytest.approx(0.3, abs=0.03)
    assert analyse(gaussian(scene, 25, rng))[0].mean() < 0.005


@pytest.mark.parametrize("p,s", [(0, 20), (0.4, 0), (0.2, 20)])
def test_blend_score_not_worse_than_single(scene, p, s):
    rng = np.random.default_rng(8)
    y = gaussian(scene, s, rng) if s else scene
    y = salt_pepper(y, p, rng) if p else y
    mixed, single = denoise(y), denoise(y, Config(blend=1))
    assert mixed.score <= single.score
    assert np.array_equal(mixed.single, single.image)
    assert sum(mixed.mix.values()) == pytest.approx(1) and min(mixed.mix.values()) >= 0


def test_clipping_tables_match_simulation():
    rng = np.random.default_rng(9)
    for x in (0, 20, 128, 240):
        y = np.clip(x + rng.normal(0, 50, 400_000), 0, 255)
        assert visible_sigma(y.mean(), 50) == pytest.approx(y.std(), abs=0.3)
        assert undo_mean_shift(y.mean(), 50) == pytest.approx(x, abs=0.5)

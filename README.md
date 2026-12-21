<div align="center">

<img src="docs/images/branch.png" width="300" alt="A budding branch">

# Budak

**A denoising layer that picks its own filters**

It measures the noise, tries filter chains as a tree, and picks the best branch without ever seeing the clean original.

[Slides](presentation/Budak.pptx) · [All results](results/bsd68/summary.md) · [Project notes (Turkish)](docs/taslak.md)

</div>

![Salt and pepper 30% plus Gaussian noise: original, noisy, best rival and Budak](figures/en/5_ornek_3_mixed.png)

## Why?

No single filter handles every noise. A median filter works on salt & pepper, NLM works on Gaussian noise. With Budak you don't say which noise you have or how strong it is: the layer measures it and builds a filter chain to match.

*Budak* is Turkish for a knot or bud on a branch, and *budamak* means to prune.

## How it works

![The search tree on a real photo](docs/images/tree.svg)

Every photo and number above is a real output of the layer, for one test photo with 30% salt & pepper plus Gaussian noise (σ = 25). The winner grew from the branch that was only second at level 1, which is why three branches stay open.

1. **Analyse:** find the broken pixels and measure the Gaussian noise level σ.
2. **Repair:** refill only the broken pixels from their healthy neighbours.
3. **Search:** try filters, score every branch, keep the best three, repeat up to three levels.
4. **Pick:** return the branch with the lowest score.

### Filter groups

The noise type decides which group of filters opens; the score picks inside the group.

| Group | Opens when | Filters |
|---|---|---|
| **Repair** | broken pixels are found | Refill (DCT re-estimation), Median fix, Bilateral fix, Adaptive median |
| **Cleaning** | Gaussian noise is measured (σ > 0) | NLM ×3, DCT, Wavelet, Total Variation, Bilateral, Gaussian, Butterworth low-pass, local Wiener |
| **Fixers** | after a cleaning filter, levels 2 and 3 | Guided NLM ×2, DCT Wiener, Detail ×2, Flat smoothing |

Strengths follow the measured σ and were tuned on 13 separate photos. We added the textbook filters (Wavelet, TV, Butterworth, local Wiener, adaptive median) to check whether a richer menu helps: TV is picked first on 43 of 68 photos at σ = 50, the other four almost never, and the average result moved by at most 0.02 dB.

There is no clean original to compare with, so the score is an estimated error:

```
score = (1 − p) × SURE + p × hidden-pixel error
```

- `p` is the share of broken pixels.
- **SURE** estimates the error on Gaussian noise from the noise level and the filter's behaviour.
- **Hidden-pixel error:** the layer hides 5% of the healthy pixels, fills them in, and compares with the real values.

<details>
<summary><b>Watch the tree grow</b></summary>

![The tree growing step by step](docs/images/tree.gif)

</details>

## Results

Average PSNR in dB (higher is better) on BSD68, 68 photos commonly used in denoising papers:

| Noise | Noisy | Budak | Best rival | Photos won |
|---|---:|---:|---:|---:|
| Salt & pepper 5% | 18.09 | **43.84** | 39.35 (inpainting) | 68/68 |
| Salt & pepper 30% | 10.32 | **34.38** | 30.25 (inpainting) | 68/68 |
| Salt & pepper 90% | 5.55 | **23.45** | 23.05 (inpainting) | 54/68 |
| Salt & pepper 10% + σ = 15 | 14.68 | **29.90** | 28.69 (adaptive median + BM3D*) | 68/68 |
| Salt & pepper 30% + σ = 25 | 10.03 | **26.47** | 25.83 (adaptive median + BM3D*) | 66/68 |
| Gaussian σ = 10 | 28.25 | 32.74 | **33.28** (BM3D*) | 7/68 |
| Gaussian σ = 25 | 20.48 | 28.28 | **28.36** (BM3D*) | 18/68 |
| Gaussian σ = 50 | 14.92 | **25.19** | 24.89 (BM3D*) | 45/68 |

\* BM3D was given the true σ. Budak measures it.

<p>
<img src="figures/en/1_tuz_biber.png" width="49%" alt="PSNR by salt and pepper density">
<img src="figures/en/2_gaussian.png" width="49%" alt="PSNR by Gaussian noise level">
</p>

## Limits

- **Slow:** 3 to 12 seconds for a 512×512 photo (BM3D takes 2 s). Fine for single photos, not for live video.
- **Behind BM3D on light Gaussian noise:** by 0.1 to 0.5 dB for σ between 10 and 25.
- **Can mistake light noise for texture:** at σ = 10 it left 3 of 68 photos uncleaned.
- **Untested on real camera noise:** all noise in the tests was added by us.

## Getting started

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

```python
import cv2
from budak import denoise

result = denoise(cv2.imread("noisy.png", cv2.IMREAD_GRAYSCALE))
cv2.imwrite("clean.png", result.image)

print(result.path)           # the filter chain it picked
print(result.sigma)          # measured Gaussian noise level
print(result.impulse_ratio)  # share of broken pixels
```

The input must be an 8-bit grayscale image.

<details>
<summary><b>Reproduce the experiments</b></summary>

```bash
uv sync --group experiments
uv run --group experiments python experiments/benchmark.py bsd68   # about 45 minutes
uv run --group experiments python experiments/summarize.py bsd68   # summary table
uv run --group experiments python experiments/figures.py           # charts
```

</details>

## Project layout

| Path | What is inside |
|---|---|
| `src/budak/analysis.py` | Noise analysis and repair |
| `src/budak/filters.py` | The filters used as branches |
| `src/budak/tree.py` | Scoring and tree search |
| `src/budak/clipping.py` | Corrects the brightness shift caused by clipping |
| `src/budak/baselines.py`, `noise.py` | Rival methods and noise models |
| `experiments/`, `results/` | Experiments and their saved results |
| `figures/`, `presentation/` | Charts and slides |

## References

The filters and SURE come from the literature. Our work is combining them into one layer that makes its own decisions, and measuring what each step adds.

- **BM3D:** K. Dabov et al., IEEE TIP, 2007
- **NLM:** A. Buades, B. Coll, J.-M. Morel, CVPR, 2005
- **SURE:** C. Stein, Annals of Statistics, 1981
- **Monte-Carlo SURE:** S. Ramani, T. Blu, M. Unser, IEEE TIP, 2008
- **Test photos (BSD):** D. Martin et al., ICCV, 2001

<sub>Course project for SEC 401.1 Basic Methods of Image Processing, 2026.</sub>

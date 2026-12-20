## PSNR (dB)

| Gürültü | Gürültülü | Budak | 1. rakip | 2. rakip | Budak 1. rakibi kaç denemede geçti |
|---|---|---|---|---|---|
| temiz | 99.00 | **75.96** | 64.25 (inpaint) | 41.41 (gaussian_lp_best) | 6/10 |
| tuz-biber %5 | 18.33 | **43.83** | 40.16 (inpaint) | 35.64 (adaptive_median) | 15/20 |
| tuz-biber %10 | 15.31 | **42.04** | 36.99 (inpaint) | 34.56 (adaptive_median) | 18/20 |
| tuz-biber %30 | 10.55 | **37.32** | 31.42 (inpaint) | 30.66 (adaptive_median) | 20/20 |
| tuz-biber %50 | 8.33 | **34.20** | 28.56 (inpaint) | 27.47 (adaptive_median) | 20/20 |
| tuz-biber %70 | 6.86 | **30.43** | 26.40 (inpaint) | 23.48 (adaptive_median) | 20/20 |
| tuz-biber %90 | 5.78 | **25.31** | 23.90 (inpaint) | 14.34 (butterworth_lp_best) | 20/20 |
| σ=10 | 28.16 | **34.20** | 34.52 (bm3d_known) | 32.56 (nlm_best) | 0/20 |
| σ=15 | 24.67 | **32.22** | 32.58 (bm3d_known) | 30.89 (am+bm3d_known) | 0/20 |
| σ=25 | 20.33 | **29.78** | 30.15 (bm3d_known) | 28.80 (am+bm3d_known) | 0/20 |
| σ=50 | 14.71 | **26.52** | 26.58 (bm3d_known) | 25.59 (am+bm3d_known) | 7/20 |
| tuz-biber %10 + σ=15 | 14.88 | **31.63** | 30.57 (am+bm3d_known) | 29.37 (nlm_best) | 20/20 |
| tuz-biber %30 + σ=25 | 10.24 | **28.21** | 27.35 (am+bm3d_known) | 26.71 (nlm_best) | 20/20 |
| tuz-biber %30 (aydınlık) | 10.35 | **38.65** | 32.16 (inpaint) | 31.88 (adaptive_median) | 20/20 |
| tuz-biber %30 (karanlık) | 9.88 | **36.71** | 31.58 (inpaint) | 30.73 (adaptive_median) | 20/20 |
| σ=25 (aydınlık) | 20.35 | **30.52** | 30.89 (bm3d_known) | 29.64 (am+bm3d_known) | 1/20 |
| σ=25 (karanlık) | 20.75 | **29.97** | 29.83 (bm3d_known) | 28.53 (am+bm3d_known) | 11/20 |

## SSIM

| Gürültü | Gürültülü | Budak | 1. rakip | 2. rakip | Budak 1. rakibi kaç denemede geçti |
|---|---|---|---|---|---|
| temiz | 1.000 | **0.984** | 0.994 (inpaint) | 0.986 (gaussian_lp_best) | 5/10 |
| tuz-biber %5 | 0.404 | **0.980** | 0.986 (inpaint) | 0.946 (adaptive_median) | 12/20 |
| tuz-biber %10 | 0.239 | **0.977** | 0.976 (inpaint) | 0.945 (adaptive_median) | 13/20 |
| tuz-biber %30 | 0.086 | **0.956** | 0.928 (inpaint) | 0.913 (adaptive_median) | 15/20 |
| tuz-biber %50 | 0.043 | **0.936** | 0.866 (inpaint) | 0.849 (adaptive_median) | 20/20 |
| tuz-biber %70 | 0.021 | **0.873** | 0.789 (inpaint) | 0.731 (adaptive_median) | 20/20 |
| tuz-biber %90 | 0.008 | **0.706** | 0.667 (inpaint) | 0.365 (butterworth_lp_best) | 18/20 |
| σ=10 | 0.704 | **0.909** | 0.916 (bm3d_known) | 0.882 (nlm_h10) | 2/20 |
| σ=15 | 0.562 | **0.875** | 0.883 (bm3d_known) | 0.842 (am+bm3d_known) | 2/20 |
| σ=25 | 0.383 | **0.810** | 0.825 (bm3d_known) | 0.778 (am+bm3d_known) | 1/20 |
| σ=50 | 0.190 | **0.691** | 0.710 (bm3d_known) | 0.665 (am+bm3d_known) | 3/20 |
| tuz-biber %10 + σ=15 | 0.213 | **0.866** | 0.841 (am+bm3d_known) | 0.808 (nlm_best) | 20/20 |
| tuz-biber %30 + σ=25 | 0.079 | **0.767** | 0.741 (am+bm3d_known) | 0.719 (nlm_best) | 20/20 |
| tuz-biber %30 (aydınlık) | 0.065 | **0.968** | 0.932 (inpaint) | 0.920 (adaptive_median) | 18/20 |
| tuz-biber %30 (karanlık) | 0.073 | **0.951** | 0.925 (inpaint) | 0.917 (adaptive_median) | 16/20 |
| σ=25 (aydınlık) | 0.331 | **0.814** | 0.829 (bm3d_known) | 0.785 (am+bm3d_known) | 0/20 |
| σ=25 (karanlık) | 0.368 | **0.801** | 0.785 (bm3d_known) | 0.741 (am+bm3d_known) | 9/20 |

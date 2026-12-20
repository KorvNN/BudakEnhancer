## PSNR (dB)

| Gürültü | Gürültülü | Budak | 1. rakip | 2. rakip | Budak 1. rakibi kaç denemede geçti |
|---|---|---|---|---|---|
| temiz | 99.00 | **98.39** | 78.50 (inpaint) | 38.53 (gaussian_lp_best) | 36/68 |
| tuz-biber %5 | 18.09 | **43.84** | 39.35 (inpaint) | 32.90 (adaptive_median) | 68/68 |
| tuz-biber %10 | 15.11 | **40.49** | 36.02 (inpaint) | 32.30 (adaptive_median) | 68/68 |
| tuz-biber %30 | 10.32 | **34.38** | 30.25 (inpaint) | 29.07 (adaptive_median) | 68/68 |
| tuz-biber %50 | 8.10 | **30.77** | 27.48 (inpaint) | 26.14 (adaptive_median) | 68/68 |
| tuz-biber %70 | 6.64 | **27.60** | 25.41 (inpaint) | 22.46 (adaptive_median) | 68/68 |
| tuz-biber %90 | 5.55 | **23.45** | 23.05 (inpaint) | 13.43 (butterworth_lp_best) | 54/68 |
| σ=10 | 28.25 | **32.75** | 33.28 (bm3d_known) | 31.72 (nlm_best) | 6/68 |
| σ=15 | 24.79 | **30.73** | 31.03 (bm3d_known) | 29.42 (nlm_best) | 10/68 |
| σ=25 | 20.48 | **28.27** | 28.36 (bm3d_known) | 26.98 (am+bm3d_known) | 14/68 |
| σ=50 | 14.92 | **25.18** | 24.89 (bm3d_known) | 24.16 (am+bm3d_known) | 42/68 |
| tuz-biber %10 + σ=15 | 14.68 | **29.91** | 28.69 (am+bm3d_known) | 28.01 (nlm_best) | 68/68 |
| tuz-biber %30 + σ=25 | 10.03 | **26.49** | 25.83 (am+bm3d_known) | 25.39 (nlm_best) | 67/68 |

## SSIM

| Gürültü | Gürültülü | Budak | 1. rakip | 2. rakip | Budak 1. rakibi kaç denemede geçti |
|---|---|---|---|---|---|
| temiz | 1.000 | **1.000** | 1.000 (inpaint) | 0.987 (gaussian_lp_best) | 20/68 |
| tuz-biber %5 | 0.432 | **0.994** | 0.991 (inpaint) | 0.947 (adaptive_median) | 58/68 |
| tuz-biber %10 | 0.264 | **0.988** | 0.981 (inpaint) | 0.944 (adaptive_median) | 58/68 |
| tuz-biber %30 | 0.099 | **0.958** | 0.927 (inpaint) | 0.909 (adaptive_median) | 62/68 |
| tuz-biber %50 | 0.050 | **0.914** | 0.860 (inpaint) | 0.840 (adaptive_median) | 64/68 |
| tuz-biber %70 | 0.025 | **0.838** | 0.776 (inpaint) | 0.715 (adaptive_median) | 64/68 |
| tuz-biber %90 | 0.009 | **0.663** | 0.643 (inpaint) | 0.331 (butterworth_lp_best) | 60/68 |
| σ=10 | 0.723 | **0.912** | 0.922 (bm3d_known) | 0.890 (nlm_best) | 6/68 |
| σ=15 | 0.590 | **0.873** | 0.879 (bm3d_known) | 0.829 (nlm_best) | 9/68 |
| σ=25 | 0.416 | **0.798** | 0.804 (bm3d_known) | 0.749 (am+bm3d_known) | 13/68 |
| σ=50 | 0.218 | **0.665** | 0.671 (bm3d_known) | 0.631 (am+bm3d_known) | 23/68 |
| tuz-biber %10 + σ=15 | 0.235 | **0.856** | 0.820 (am+bm3d_known) | 0.801 (nlm_best) | 67/68 |
| tuz-biber %30 + σ=25 | 0.092 | **0.735** | 0.717 (am+bm3d_known) | 0.698 (nlm_best) | 64/68 |

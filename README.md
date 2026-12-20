# Budak

Görüntüdeki gürültüyü analiz eden, filtre zincirlerini ağaç şeklinde deneyen ve temiz orijinali görmeden en iyisini seçen görüntü iyileştirme layer'ı.

Yöntem, sonuçlar ve bilinen zayıf yanlar: [docs/taslak.md](docs/taslak.md)

```bash
uv sync
uv run pytest                            # testler
uv run python experiments/benchmark.py   # ana deney (~12 dk), çıktısı results/
```

```python
import cv2
from budak import denoise

sonuc = denoise(cv2.imread("gurultulu.png", 0))
cv2.imwrite("temiz.png", sonuc.image)
print(sonuc.path, sonuc.sigma, sonuc.impulse_ratio)
```

Kod: `analysis.py` (analiz ve onarım), `filters.py` (dallar), `tree.py` (puan ve arama), `baselines.py` (rakipler), `noise.py` (gürültü modelleri).

# Proje taslağı: kendi filtre zincirini seçen gürültü giderme layer'ı

## Problem
Tek bir en iyi filtre yok: median tuz-biberde, NLM Gaussian'da iyi. NLM de ancak ayarı gürültüye uyarsa çalışıyor. Filtreyi ve ayarını elle seçmek yerine bunu layer'ın kendisine yaptırıyoruz.

## Yöntem
1. **Analiz:** Düz bölgelerden Gaussian şiddetini (σ) ölç; ölçülen şey dokuya benziyorsa gürültü sayma. 0 ya da 255 olan pikselin tuz-biber mi yoksa kırpılmış Gaussian mı olduğuna olasılıkla karar ver.
2. **Onarım:** Sadece bozuk pikselleri sağlam komşularından doldur. Sonra bu pikselleri DCT ile 25 tur yeniden tahmin et: önce kaba yapı, sonra ince detay.
3. **Ağaç:** Filtreleri (NLM, DCT, wavelet, TV, bilateral, Gaussian, Butterworth, yerel Wiener) ve yan etkilerini düzeltenleri dene, puanla, en iyi 3 dalla devam et. En fazla 3 adım; %1'den az kazandıran dal kesilir.
4. **Puan:** Temiz orijinali görmeden tahmin edilen hata (MSE).
   - Gaussian için SURE formülü.
   - Tuz-biber için sağlam piksellerin %5'ini saklayıp geri tahmin ettirme.
5. **Bitiriş:** En düşük puanlı dalı seç. Kırpma yüzünden açılan karanlık ve koyulaşan aydınlık yerleri düzelt.

## Katkımız ne, ne değil?
- Switching filtre, NLM, SURE ve σ tahmini literatürde var. Bunları biz bulmadık.
- Bizim yaptığımız: hepsini kendi kararını veren tek bir layer'da birleştirmek ve her parçanın katkısını ölçmek.

## Sonuçlar
BSD68: makalelerde kullanılan 68 gri doğal fotoğraf. Ortalama PSNR (dB, yüksek iyi). Parametreler ayrı 13 görüntüde seçildi.

| Gürültü | Gürültülü | Budak | En iyi rakip | Budak kaç görüntüde önde |
|---|---|---|---|---|
| Tuz-biber %5 | 18.09 | **43.84** | 39.35 (inpainting) | 68/68 |
| Tuz-biber %10 | 15.11 | **40.49** | 36.02 (inpainting) | 68/68 |
| Tuz-biber %30 | 10.32 | **34.38** | 30.25 (inpainting) | 68/68 |
| Tuz-biber %50 | 8.10 | **30.77** | 27.48 (inpainting) | 68/68 |
| Tuz-biber %70 | 6.64 | **27.60** | 25.41 (inpainting) | 68/68 |
| Tuz-biber %90 | 5.55 | **23.45** | 23.05 (inpainting) | 54/68 |
| %10 + σ=15 | 14.68 | **29.90** | 28.69 (adaptive median + BM3D*) | 68/68 |
| %30 + σ=25 | 10.03 | **26.47** | 25.83 (adaptive median + BM3D*) | 66/68 |
| Gaussian σ=10 | 28.25 | 32.74 | **33.28** (BM3D*) | 7/68 |
| Gaussian σ=15 | 24.79 | 30.72 | **31.03** (BM3D*) | 8/68 |
| Gaussian σ=25 | 20.48 | 28.28 | **28.36** (BM3D*) | 18/68 |
| Gaussian σ=50 | 14.92 | **25.19** | 24.89 (BM3D*) | 45/68 |

\* Gerçek σ bu rakiplere elden verildi, Budak kendisi ölçtü. σ=50'deki üstünlükte kırpma düzeltmesinin payı var; BM3D'de böyle bir adım yok.

- **SSIM:** Tuz-biber ve karışıkta Budak, Gaussian'ın dört seviyesinde de BM3D ortalamada önde (σ=50'de 0.665'e karşı 0.671).
- **Ders filtreleri:** Butterworth low-pass, en iyi kesme frekansı orijinale bakılarak seçildiği halde σ=25'te 26.47 dB.
- **Ders filtreleri dal olarak (21 Aralık):** Wavelet, TV, Butterworth, yerel Wiener ve adaptive median ağaca eklendi (güçleri `experiments/tune_new_filters.py`, 13 ayar fotoğrafı). TV σ=50'de 68 fotoğrafın 43'ünde ilk filtre; wavelet, Butterworth ve yerel Wiener 408 Gaussian/karışık testin toplam 3'ünde; adaptive median hiç seçilmedi. Ortalama sonuç her durumda en fazla 0.02 dB değişti.
- **Dal seçimi:** σ=25'te seçilen dal 28.28, denenen dalların gerçek en iyisi 28.31 dB.
- **Adımların katkısı (σ=25):** tek filtre 27.70, iki filtre 28.23, üç filtre 28.28 dB.
- **Tekrarlı doldurmanın katkısı (%30 tuz-biber):** 32.23'ten 34.38 dB'e.

Görseller: `figures/en/`. Türkçeleri repoda yok, `experiments/figures.py` ikisini de çizer.

Tam tablo: `results/bsd68/summary.md`.

## Zayıf yanlar (raporda saklamayacağız)
- **Sadece Gaussian'da BM3D'nin gerisinde:** σ=10-25 arasında 0.09-0.53 dB.
- **Kaliteli ama yavaş:** 512x512 görüntü Gaussian'da 3.5, tuz-biberde 3.5-12, karışıkta 10-11 sn. BM3D 2 sn, median 0.0001 sn. Canlı videoda kullanılamaz, tek tek fotoğraflar için uygundur.
- **Hafif gürültüyle doku karışabiliyor:** σ=10'da 68 görüntünün 3'ünde gürültüyü doku sanıp hiç temizlemedi. Tersine, eski ve kumlu görüntülerde (barbara, boat, peppers) temiz hali gürültülü sanıyor. BSD68'in temiz görüntülerinde bu hiç olmadı (0/68).
- **3 dal açık tutmanın kazancı küçük:** 0.1 dB'in altında. En iyi 5 dalı karıştırmayı da denedik; en fazla 0.06 dB kazandırdığı için çıkardık.
- **Puan gerçek hataya eşit değil:** Gaussian ve karışıkta hatayı çoğu zaman olduğundan düşük tahmin ediyor, bazen sıfırın altına iniyor. Dalları sıralaması iyi: seçilen dal, denenenlerin en iyisinden ortalama 0.01-0.04 dB geride (rastgele dal yaklaşık 1 dB).
- **Gerçek kamera gürültüsünde denenmedi.** Gürültünün hepsi yapay.

## Kalan işler
- [x] Doku kontrolü: eşik 13 ayar görüntüsünde seçildi (`experiments/tune_texture.py`)
- [x] Grafikler (`figures/`)
- [ ] README ve rapor
- [x] Sunum: `presentation/Budak.pptx` (İngilizce, 24 slayt)

## Sunum akışı
1. Problem: tek en iyi filtre yok
2. Layer şeması: analiz, onarım, ağaç, puan
3. Orijinali görmeden nasıl puanlıyoruz
4. Sonuçlar: BSD68'de rakiplerle karşılaştırma
5. Her adım ne kazandırdı
6. Zayıf yanlar: yavaşlık ve nerede kullanılır, nerede kullanılmaz

# Proje taslağı: kendi filtre zincirini seçen gürültü giderme layer'ı

## Problem
Tek bir en iyi filtre yok: median tuz-biberde, NLM Gaussian'da iyi. NLM de ancak ayarı gürültüye uyarsa çalışıyor. Filtreyi ve ayarını elle seçmek yerine bunu layer'ın kendisine yaptırıyoruz.

## Yöntem
1. **Analiz:** Düz bölgelerden Gaussian şiddetini (σ) ölç; ölçülen şey dokuya benziyorsa gürültü sayma. 0 ya da 255 olan pikselin tuz-biber mi yoksa kırpılmış Gaussian mı olduğuna olasılıkla karar ver.
2. **Onarım:** Sadece bozuk pikselleri sağlam komşularından doldur. Sonra bu pikselleri DCT ile 25 tur yeniden tahmin et: önce kaba yapı, sonra ince detay.
3. **Ağaç:** Filtreleri (NLM, DCT, bilateral, Gaussian) ve yan etkilerini düzeltenleri dene, puanla, en iyi 3 dalla devam et. En fazla 3 adım; %1'den az kazandıran dal kesilir.
4. **Puan:** Temiz orijinali görmeden tahmin edilen hata (MSE).
   - Gaussian için SURE formülü.
   - Tuz-biber için sağlam piksellerin %5'ini saklayıp geri tahmin ettirme.
5. **Bitiriş:** En iyi 5 dalın ağırlıklı ortalamasını al. Kırpma yüzünden açılan karanlık ve koyulaşan aydınlık yerleri düzelt.

## Katkımız ne, ne değil?
- Switching filtre, NLM, SURE ve σ tahmini literatürde var. Bunları biz bulmadık.
- Bizim yaptığımız: hepsini kendi kararını veren tek bir layer'da birleştirmek ve her parçanın katkısını ölçmek.

## İlk sonuçlar (ilk sürüm, yenilenecek)
10 test görüntüsü, 2 farklı rastgele gürültü, ortalama PSNR (dB, yüksek iyi).

| Gürültü | Gürültülü | Bizim layer | En iyi rakip |
|---|---|---|---|
| Tuz-biber %5 | 18.33 | **41.38** | 35.64 (adaptive median) |
| Tuz-biber %30 | 10.55 | **34.28** | 30.66 (adaptive median) |
| Tuz-biber %70 | 6.86 | **28.44** | 23.48 (adaptive median) |
| Tuz-biber %90 | 5.78 | **24.47** | 12.15 (mean) |
| Gaussian σ=10 | 28.16 | **33.61** | 32.54 (NLM*) |
| Gaussian σ=25 | 20.33 | **29.37** | 27.97 (NLM*) |
| Gaussian σ=50 | 14.71 | **25.93** | 24.04 (NLM*) |
| %10 + σ=15 | 14.88 | **31.21** | 29.12 (adaptive median + NLM*) |
| %30 + σ=25 | 10.24 | 26.42 | 26.43 (adaptive median + NLM*) |

\* Bu rakiplere gerçek σ'yı biz verdik (h=σ), bizim layer kendisi ölçtü. h ayrıca optimize edilmedi.

**Dal seçimi:** σ=25'te seçilen dal 29.37 dB, denenen dalların gerçek en iyisi 29.38 dB.

**Adımların katkısı (σ=25):** tek filtre 28.88, iki filtre 29.19, üç filtre 29.37 dB.

## Zayıf yanlar (raporda saklamayacağız)
- **Bazı temiz görüntülere dokunuyor.** İlk sürüm 10 temiz görüntünün 4'ünü gürültülü sandı. Doku kontrolü ekledik: baboon düzeldi, barbara, boat ve peppers (σ≈3.6-3.9) kaldı. Bu üçünde fotoğrafın kendi kumlanması ölçülüyor olabilir, kanıtlamadık. Hafif tuz-biberde de puan kaybettiriyor: %5'te sadece onarım yapsaydı 42.57 dB alacaktı.
- **Doku kontrolünün bedeli var:** Dokulu bir görüntüdeki gerçek ama çok hafif gürültüyü (σ≈3-5) bazen temizlemiyor.
- **Ağır karışık gürültüde** (%30 + σ=25) rakiple berabere.
- **3 dal açık tutmanın kazancı küçük:** tek dalla 29.26, üç dalla 29.37 dB (σ=25).
- **Yavaş:** Gaussian'lı 512x512 görüntü yaklaşık 5 sn.
- Daha güçlü bir yöntemle (BM3D, derin öğrenme) henüz karşılaştırılmadı.

## Kalan işler
- [x] Doku kontrolü: eşik 13 ayar görüntüsünde seçildi (`experiments/tune_texture.py`)
- [ ] Grafikler: PSNR - gürültü şiddeti, tahmini hata - gerçek hata, adım adım katkı
- [ ] README ve rapor
- [ ] Sunum

## Sunum akışı
1. Problem: tek en iyi filtre yok
2. Layer şeması: analiz, onarım, ağaç, puan
3. Orijinali görmeden nasıl puanlıyoruz
4. Sonuçlar: şiddet, parlaklık, görüntü içeriği
5. Her adım ne kazandırdı
6. Zayıf yanlar

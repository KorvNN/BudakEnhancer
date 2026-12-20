# Proje taslağı: kendi filtre zincirini seçen gürültü giderme layer'ı

## Problem
Tek bir en iyi filtre yok: median tuz-biberde, NLM Gaussian'da iyi. NLM de ancak ayarı gürültüye uyarsa çalışıyor. Filtreyi ve ayarını elle seçmek yerine bunu layer'ın kendisine yaptırıyoruz.

## Yöntem
1. **Analiz:** 0/255'e fırlamış, komşusuna uymayan pikselleri bul (tuz-biber). Düz bölgelerden Gaussian şiddetini (σ) ölç.
2. **Onarım:** Sadece bozuk pikselleri sağlam komşularından doldur. Komşu yetmezse pencereyi büyüt.
3. **Ağaç:** Filtreleri dene, puanla, en iyi 3 dalla devam et. Filtrenin yan etkisini düzelten filtreler de dallarda var. En fazla 3 adım; %1'den az kazandıran dal kesilir.
4. **Puan:** Temiz orijinali görmeden tahmin edilen hata (MSE).
   - Gaussian için SURE formülü.
   - Tuz-biber için sağlam piksellerin %5'ini saklayıp geri tahmin ettirme.

## Katkımız ne, ne değil?
- Switching filtre, NLM, SURE ve σ tahmini literatürde var. Bunları biz bulmadık.
- Bizim yaptığımız: hepsini kendi kararını veren tek bir layer'da birleştirmek ve her parçanın katkısını ölçmek.

## İlk sonuçlar
10 test görüntüsü, 2 farklı rastgele gürültü, ortalama PSNR (dB, yüksek iyi).

| Gürültü | Gürültülü | Bizim layer | En iyi rakip |
|---|---|---|---|
| Tuz-biber %5 | 18.33 | **41.31** | 35.64 (adaptive median) |
| Tuz-biber %30 | 10.55 | **34.23** | 30.66 (adaptive median) |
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
- **Temiz görüntüyü bozabiliyor.** 10 temiz görüntünün 4'ünde (baboon, barbara, boat, peppers) dokuyu σ≈3.5-3.9 gürültü sandı. Aynı hata hafif tuz-biberde de puan kaybettiriyor: %5'te sadece onarım yapsaydı 42.57 dB alacaktı.
- **Ağır karışık gürültüde** (%30 + σ=25) rakiple berabere.
- **3 dal açık tutmanın kazancı küçük:** tek dalla 29.26, üç dalla 29.37 dB (σ=25).
- **Yavaş:** Gaussian'lı 512x512 görüntü yaklaşık 5 sn.
- Daha güçlü bir yöntemle (BM3D, derin öğrenme) henüz karşılaştırılmadı.

## Kalan işler
- [ ] Temiz görüntüyü bozma sorununa çözüm (test setine bakmadan, ayar setinde)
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

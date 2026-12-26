# Salı 29.12.2026 paketi (önden hazır, render ve yükleme yok)

Salı 18:47 üretimi konu seçmez; bu iki projeyi üretir. Hazırlık 23.12.2026'da yapıldı; rakamlar o gün veriyle
doğrulandı. Cuma paketinin (`docs/CUMA-PAKETI-2026-12-26.md`) üstüne kurulu.

## Konu seçimi

- `python -m hat radar` (V21): 1. sıra #5 sağlık ("How Long Would You Live If Born Elsewhere?", veri depoda hazır,
  yılbaşı zamanlaması). Son uzun video para (cuma), ondan önceki sağlık; aynı aile art arda gelmiyor.
- Short'lar: sağlık 3 (uzun videodan) + nüfus 3 (doğurganlık). Cuma konularına (1800'den bugüne gelir, kömür ve
  rüzgâr, Çin ve Hindistan şehirleri) dokunulmadı. Yayın sırası sağlık / nüfus dönüşümlü: art arda en çok 1.
- Sağlık teması salı uzun videosunun (ABD sağlık harcaması) devamı değil: harcama yok, yalnız yaşam beklentisi
  coğrafyası. Metin örtüşmesi ve başlık benzerliği kapıda ölçüldü.

## Projeler

| Proje | Parça | Başlık | Vay puanı |
|---|---|---|---:|
| `v3-born-elsewhere` | uzun | How Long Would You Live If Born Elsewhere? | 3 |
| `v3-born-elsewhere` | short-1-one-island | Same island, 12 years apart: Haiti vs the Dominican Republic | 4 |
| `v3-born-elsewhere` | short-2-botswana | Botswana gained 21 years of life expectancy since 2000 | 4 |
| `v3-born-elsewhere` | short-3-russia-finland | Russia and Finland are neighbours. Their lives are 8.5 years apart | 4 |
| `v2-fertility-1229` | short-1-two-thirds | 67% of people now live where families have fewer than 2.1 kids | 4 |
| `v2-fertility-1229` | short-2-iran | Iran went from 6.6 children per woman to 2.0 in 20 years | 5 |
| `v2-fertility-1229` | short-3-india | India now has fewer than 2.1 children per woman | 5 |

## 23.12'de yapılan kontroller

- `python -m hat dogrula`: iki projede tüm iddialar veriyle tutuyor, kaynağı gösterilmemiş rakam yok.
- `python -m hat ozgunluk`: kanal kaydına cuma paketinin 9 parçası eklenmiş varsayılarak (salı üretiminde durum bu
  olacak) ikisi de GEÇTİ. Uzun video: başlık kalıbı `question`, küçük resim `map`, kanca `map`, tema `grafit`
  (önceki iki uzun: murekkep, bordo).
- V19: uzun videoda başlıkta rakam yok, ilk 30 sn'de 30 (yıl farkı); 75–105 sn arasında soru (tahmini 92. sn).
  Altı Short'un başlık rakamı ilk ~3 sn'de.
- Short görsel dizileri kanal kaydı, cuma paketi ve birbirleriyle (projeler arası) < 0,6 benzer.
- Her sahne `render.still` ile tek kare çizildi (hata yok).
- Uzun video 1.528 kelime (~10 dk), 9 bölüm, açık döngü (tek ada: Haiti / Dominik Cumh.) son üçte birde.

## 26.12 denetimi (26 Aralık paketinin kapıda takıldığı noktalar, render almadan)

Aynı ses ve hızla sahne süreleri ölçüldü; kanal kaydında artık cuma paketinin 9 parçası da var.

- **5,5 sn sınırı:** 6 Short sahnesi aşıyordu (i02 7,0; i05 10,2; p01 ve p02 6,0; p04 7,5; r01 5,8; r03 6,4; n03 7,0).
  Bölündü ya da kısaltıldı; şimdi en uzunu 5,3 sn. Uzun videoda uzun cümle içinde çekim kendiliğinden değişiyor.
- **Bölüm açılışları:** 5 bölüm (b06, b10, b27, b43, b46) artık rakam ya da soruyla açılıyor.
- **Üst üste metin sahnesi:** sondaki 8'lik seri 4'e indi (b45b Haiti grafiği, b46b sayaç).
- **Çekim dizisi benzerliği:** russia-finland 0,71 ve two-thirds 0,62 idi; şimdi altı Short da 0,60'ın altında.
- **Metin düzeltmesi (veri aynı, ifade yanlıştı):** "fark 1950'de zirve yaptı, o günden beri kapanıyor" yıllık seride
  tutmuyor (1960, 1972, 1975–79, 2001 ve 2010'da 1950'den büyük). Yerine "1950'dekinden küçük, düz bir çizgi değil".
  "Gelir farkı iki yüzyıl boyunca büyüdü" → "2023'te 1950'dekinden çok daha büyük". "Hiçbir sayı bu kadar iyileşmedi"
  cümlesi çıktı (gelir 16 kat arttı).
- **Görsel düzeltme:** yaşam beklentisi 100 kişilik ızgarayla gösteriliyordu ("100 kişiden 55'i" gibi okunuyordu);
  yerine grafik, sayaç ve küre geldi.

## Kod değişikliği

- `hat/factcheck.py`: yeni iddia türü `share` — bir koşulu sağlayan ülkelerde yaşayan nüfusun (ya da başka bir ağırlık
  sütununun) yüzdesi. "İnsanlığın %67,1'i 2,1'in altında" iddiası için. Test: `tests/test_factcheck.py`.

## Önerilen yayın saatleri (V23 kuralı, 29.12 21:00 TR onayı ve cuma paketinin önerilen saatleri varsayımıyla)

| Parça | TR saati |
|---|---|
| Uzun video | Per 31.12 03:00 |
| short-1-one-island (sağlık) | Paz 03.01 02:00 |
| short-2-iran (nüfus) | Paz 03.01 14:00 |
| short-2-botswana (sağlık) | Pzt 04.01 02:00 |
| short-1-two-thirds (nüfus) | Pzt 04.01 14:00 |
| short-3-russia-finland (sağlık) | Sal 05.01 02:00 |
| short-3-india (nüfus) | Sal 05.01 14:00 |

Bu sırada iki nüfus Short'u arasında hep bir sağlık Short'u ve 24 saat var; sıra korunmalı.

Cuma Short'ları 29.12–02.01 yuvalarını dolduruyor; ilk boş yuva 03.01. Yayın günü üretim
`python -m hat takvim --oner 6` ile yeniden kontrol eder.

## Salı üretiminde kalan iş

`python -m hat uret v3-born-elsewhere`, `uret v2-fertility-1229`; kalite kapısı, 10 dil çeviri + dublaj,
`ozgunluk-kaydet`. Sağlık ailesi: "tavsiye değildir" satırı otomatik; Ekrem'in sesli girişi isteğe bağlı.

## 27.12 Short kuralları (FORMAT-V3 §10)

6 Short kısaltıldı (39–65 kelime): en güçlü cevap sona yakın, kapanış tek kısa soru, "link below" yok, `mechanism`
yazılı. Rakam doğrulaması ve çekim dizisi sınırı (< 0,60; önceki paketler sırayla eklenmiş sayılarak) yeniden geçti.
Yukarıdaki sahne adlarından bir kısmı artık yok.

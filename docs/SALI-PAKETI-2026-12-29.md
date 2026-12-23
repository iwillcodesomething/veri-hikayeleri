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

Cuma Short'ları 29.12–02.01 yuvalarını dolduruyor; ilk boş yuva 03.01. Yayın günü üretim
`python -m hat takvim --oner 6` ile yeniden kontrol eder.

## Salı üretiminde kalan iş

`python -m hat uret v3-born-elsewhere`, `uret v2-fertility-1229`; kalite kapısı, 10 dil çeviri + dublaj,
`ozgunluk-kaydet`. Sağlık ailesi: "tavsiye değildir" satırı otomatik; Ekrem'in sesli girişi isteğe bağlı.

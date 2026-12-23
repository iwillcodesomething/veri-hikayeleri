# Cuma 1.1.2027 paketi (önden hazır, render ve yükleme yok)

Cuma 18:47 üretimi konu seçmez; bu üç projeyi üretir. Hazırlık 23.12.2026'da yapıldı; rakamlar o gün veriyle
doğrulandı. Salı paketinin (`docs/SALI-PAKETI-2026-12-29.md`) üstüne kurulu. (Paket görevde "2 Ocak cuma" diye
geçiyor; 2027'de cuma 1 Ocak. Üretim günü yılbaşı, rutin yine cuma 18:47'de çalışır.)

## Konu seçimi

- `python -m hat radar` (V21): #4 para ve #5 sağlık önceki paketlerde kullanıldı; sıradaki #3 teknoloji
  ("The Internet: 1% to 95% in One Lifetime"). Son uzun video sağlık, ondan önceki para; aynı aile art arda gelmiyor.
- Veri depoda yoktu: Gapminder Systema Globalis'ten internet kullanıcıları (nüfusun %'si) ve 100 kişi başına mobil
  abonelik eklendi (`gapminder_digital`, kaynak ITU / Dünya Bankası WDI, nüfus UN WPP 2024, CC BY 4.0). Aynı
  depodaki "inflation" sütunu GSYH deflatörü olduğu için (TÜFE değil) alınmadı.
- Short'lar: internet 3 (uzun videodan) + mobil hat 2 (teknoloji) + güneş 3 (enerji, üretim kuralındaki güneş
  önceliği). Önceki paketlerin konularına (gelir, kömür/rüzgâr, şehirler, yaşam beklentisi, doğurganlık)
  dokunulmadı. Yayın sırası teknoloji / enerji dönüşümlü: aynı aile art arda en çok 2.

## Projeler

| Proje | Parça | Başlık | Vay puanı |
|---|---|---|---:|
| `v3-internet` | uzun | The Internet: 1% to 95% in One Lifetime | 3 |
| `v3-internet` | short-1-korea | South Korea: 0.02% online in 1990. 97.9% now | 4 |
| `v3-internet` | short-2-india | India has almost 3 times as many internet users as the USA | 5 |
| `v3-internet` | short-3-offline | 2.15 billion people are still offline | 4 |
| `v2-phones-0101` | short-1-uae | The UAE has 203 phone lines for every 100 people | 4 |
| `v2-phones-0101` | short-2-bangladesh | Bangladesh: 0.2 phone lines per 100 people in 2000. Now 108 | 4 |
| `v2-solar-0101` | short-1-eu | In 2024, the sun passed coal in EU electricity | 4 |
| `v2-solar-0101` | short-2-world | Solar power grew almost 11 times in 10 years | 4 |
| `v2-solar-0101` | short-3-brazil | Brazil: solar went from 0.01% of its power to 11.8% in 10 years | 4 |

Vay puanları `data/vay-puanlari.yaml`'da; sekiz Short'un hepsi ≥4.

## 23.12'de yapılan kontroller

- `python -m hat dogrula`: üç projede tüm iddialar veriyle tutuyor, kaynağı gösterilmemiş rakam yok.
- `python -m hat ozgunluk`: kanal kaydına cuma 26.12 ve salı 29.12 paketlerinin parçaları eklenmiş varsayılarak
  (cuma üretiminde durum bu olacak) üçü de GEÇTİ. Short görsel dizileri önceki 27 Short'a en çok 0,59, paket içinde
  projeler arası en çok 0,50 benzer. Uzun video: başlık kalıbı `two_part`, küçük resim `before_after`,
  kanca `timeline`, tema `gunes` (önceki uzun: map / grafit).
- V19: uzun videoda başlıktaki rakamlar ilk 30 sn'de; 75–105 sn arasında kanca (tahmini 88. sn). Sekiz Short'un
  başlık rakamı ilk ~3 sn'de.
- Her sahne `render.still` ile tek kare çizildi (109 kare, hata yok).
- Uzun video 1.491 kelime (~10 dk), 9 bölüm, açık döngü (en büyük sıçrama: Irak, 2010→2024 +79,0 puan) son üçte birde.
- Dikkat: veri "kullanıcı" sayısı, yani son 3 ayda en az bir kez internete giren kişi; mobil abonelik hat sayar,
  kişi değil (bu yüzden 100'ün üstüne çıkar). İkisi de metinde ve açıklamalarda söyleniyor.

## Kod değişikliği

- `hat/factcheck.py`: yeni iddia türleri `wmean` (nüfus ağırlıklı ortalama: "dünyanın %72,7'si çevrimiçi") ve
  `total` (ülke başına bir ifadenin toplamı: "2,15 milyar kişi çevrimdışı"). Testler `tests/test_factcheck.py`.
- `data/sources.yaml`: `gapminder_digital` veri kümesi; özüt `data/extracts/gapminder_digital.csv`.
- `tests/test_cuma_0101_paketi.py`: paket 1 uzun + 8 Short, rakamlar ve V19.

## Önerilen yayın saatleri (V23 kuralı; cuma 26.12 ve salı 29.12 paketlerinin önerilen saatleri varsayımıyla)

29.12–05.01 dolu: cuma Short'ları 29.12–02.01, salı Short'ları 03.01–05.01, uzun videolar 28.12 ve 31.12 03:00.

| Parça | TR saati |
|---|---|
| Uzun video | Paz 03.01 03:00 (02:00 Short'undan 60 dk sonra) |
| short-1-korea (teknoloji) | Çar 06.01 02:00 |
| short-1-eu (enerji) | Çar 06.01 14:00 |
| short-2-india (teknoloji) | Per 07.01 02:00 |
| short-2-world (enerji) | Per 07.01 14:00 |
| short-1-uae (teknoloji) | Cum 08.01 02:00 |
| short-3-offline (teknoloji) | Cum 08.01 14:00 |
| short-3-brazil (enerji) | Cmt 09.01 02:00 |
| short-2-bangladesh (teknoloji) | Cmt 09.01 14:00 |

Bu dağılım 06–09.01 yuvalarını kullanıyor; 5 Ocak salı üretiminin Short'ları 10.01'den başlar. Yayın günü üretim
`python -m hat takvim --oner 8` ile yeniden kontrol eder.

## Cuma üretiminde kalan iş

`python -m hat uret v3-internet`, `uret v2-phones-0101`, `uret v2-solar-0101`; kalite kapısı, 10 dil çeviri +
dublaj, `ozgunluk-kaydet`. Üretim rutininin "hazır paketler" bölümüne 1 Ocak için bu üç proje eklenmeli.

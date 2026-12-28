# Cuma 1.1.2027 paketi (önden hazır, render ve yükleme yok)

> **Geçerli liste (28.12):** Cuma üretimi `v3-internet` (uzun + 3 Short) + **`v2-solar-0105`** (2) + **`v2-cities-0105`**
> (2) üretir: 1 uzun + 7 Short. `v2-phones-0101` 5 Ocak paketine geçti, `v2-fertility-1229` yedekte. Neden: nüfus en zayıf
> konu (48 saatte ortanca 26; güneş 82, şehir 70) ve 13–21 Ocak'ta 4 nüfus Short'u zaten planlı. `v2-solar-0101` 29
> Aralık'ta. Aşağıdaki proje notları o projeler için geçerlidir; yerleri değişti.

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

## 26.12 ön denetimi (render almadan, 29.12 paketiyle aynı kurallar)

Kanal kaydına 26.12 (gerçek) ve 29.12 (hazır) paketleri eklenmiş varsayıldı.

- **5,5 sn sınırı:** 9 Short sahnesi sınırda ya da üstündeydi (en uzunu s02, 9,5 sn). Bölündü ya da kısaltıldı; şimdi
  en uzunu 5,4 sn.
- **Bölüm açılışları:** n08, n12, n22, n36, n40, n43 artık rakam ya da soruyla açılıyor.
- **Üst üste metin sahnesi:** sondaki 6'lık seri en çok 3'e indi (n42 sayaç, n42b Uganda grafiği).
- **Çekim dizisi benzerliği:** 8 Short da 0,60'ın altında; paket içi projeler arası da ölçüldü.
- **Veriyle düzeltilen ifadeler:**
  - Çevrimdışı nüfusta üçüncü ülke Pakistan değil Çin (114 milyon; yeni iddia `cn_offline`). Sıra: Hindistan, Nijerya,
    Çin, Pakistan.
  - "2010'dan beri en çok kullanıcı kazanan ülke" → "çevrimiçi payı en çok artan yer" (kullanıcı sayısında Hindistan önde).
  - AB Short'u: "on yıl önce" 2024'ten 2015'e dokuz yıldı → "2015'te".
  - BAE Short'u: "herkesin bir hattı var" veriden çıkmaz (abonelik hat sayar) → "herkese iki kez yetecek kadar hat".
  - Bangladeş: "o telefonlar sayesinde" neden-sonuç iddiası çıktı.
  - Güneş: "şebekede neredeyse hiçbir şey bu kadar hızlı büyümüyor" → "başka hiçbir büyük kaynak" (yeni iddia
    `w_fastest`: rüzgâr, kömür, gaz, nükleer ve suyla karşılaştırıldı). "Eğri hep yukarı kıvrılıyor" → "hâlâ".
  - "Elektrik: bir yüzyıl" yazısının depoda kaynağı yoktu; çıktı.
- **Yarım kalan çizgiler:** `anim` süresi sahneden uzunsa grafik sonuna varmadan kesiliyordu (AB'de iki çizgi hiç
  kesişmiyordu). `hat/v2/beats.py`: animasyon sahnenin %80'inde biter. 29.12 paketindeki Hindistan sahnesi de düzelir.
- Her Short sahnesinin gerçek süresindeki son karesi çizildi ve bakıldı.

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
| short-1-chile (güneş) | Çar 06.01 14:00 |
| short-2-india (teknoloji) | Per 07.01 02:00 |
| short-1-turkey (şehir) | Per 07.01 14:00 |
| short-3-offline (teknoloji) | Cum 08.01 02:00 |
| short-2-vietnam (güneş) | Cum 08.01 14:00 |
| short-2-egypt (şehir) | Cmt 09.01 02:00 |

Bu dağılım 06–09.01 yuvalarını kullanıyor; 5 Ocak salı üretiminin Short'ları 09.01 14:00'ten başlar. Yayın günü üretim
`python -m hat takvim --oner 7` ile yeniden kontrol eder.

## Cuma üretiminde kalan iş

`python -m hat uret v3-internet`, `uret v2-solar-0105`, `uret v2-cities-0105`; kalite kapısı, 10 dil çeviri +
dublaj, `ozgunluk-kaydet`. Üretim rutininin "hazır paketler" bölümüne 1 Ocak için bu üç proje eklenmeli.

## 27.12 Short kuralları (FORMAT-V3 §10)

8 Short kısaltıldı (39–65 kelime): en güçlü cevap sona yakın, kapanış tek kısa soru, "link below" yok, `mechanism`
yazılı. Rakam doğrulaması ve çekim dizisi sınırı (< 0,60; önceki paketler sırayla eklenmiş sayılarak) yeniden geçti.
Yukarıdaki sahne adlarından bir kısmı artık yok.

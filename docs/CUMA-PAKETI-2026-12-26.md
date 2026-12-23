# Cuma 26.12.2026 paketi (önden hazır, render ve yükleme yok)

Cuma 18:47 üretimi konu seçmez; bu üç projeyi üretir. Hazırlık 23.12.2026'da yapıldı; rakamlar o gün veriyle doğrulandı.

## Konu seçimi

- `python -m hat radar` (V21) sırası: 1–2 sağlık (#5, #9), 3 para (#4, veri bu dalda eklendi), 4 enerji (#7).
  Salı uzun videosu sağlıktı; KONULAR kuralı aynı aileyi art arda iki uzun videoda istemiyor → uzun video **#4 para**.
  #7 (güneş) Pilot 1 ve salı güneş Short'larıyla örtüşüyor.
- Short'lar: para (uzun videodan 3), enerji 3 (kömür ve rüzgâr; güneş serisi salı yapıldı), şehir 2.
  Aynı aileden art arda en çok 3 Short kuralı yayın sırasında korunur (aşağıdaki saatler).

## Projeler

| Proje | Parça | Başlık | Vay puanı |
|---|---|---|---:|
| `v3-money-1800` | uzun | You'd Be 16 Times Poorer in 1800 | 3 |
| `v3-money-1800` | short-1-seven | 7 countries aren't even twice as rich as in 1800 | 4 |
| `v3-money-1800` | short-2-korea-ghana | 1960: Ghana was richer than South Korea. Now Korea is 7.4x richer | 4 |
| `v3-money-1800` | short-3-two-days | What Burundi earns in a year, Singapore earns in 2.3 days | 4 |
| `v2-energy-1226` | short-1-britain-coal | In 2012, coal made 39% of Britain's power. Now it's 0.1% | 5 |
| `v2-energy-1226` | short-2-denmark-wind | Denmark gets 58% of its electricity from wind | 4 |
| `v2-energy-1226` | short-3-greece-coal | Greece: coal went from 65% of its power to 4.7% | 4 |
| `v2-cities-1226` | short-1-china-cities | China's cities gained 738 million people since 1980 | 4 |
| `v2-cities-1226` | short-2-india-countryside | India's countryside alone has 938 million people | 5 |

Puanlar `data/vay-puanlari.yaml`'da (V17, izlenmeden önce yazıldı; değiştirilmez). Bir para Short'u ("China was poorer
in 1950 than in 1800") puanı 3 kaldığı için pakete alınmadı; Çin hikâyesi uzun videoda duruyor.

## 23.12'de yapılan kontroller

- `python -m hat dogrula <proje>`: üç projede tüm iddialar veriyle tutuyor, kaynağı gösterilmemiş rakam yok.
- `python -m hat ozgunluk <proje>` (kanal kaydı `/mnt/project-files/youtube/ozgunluk-kaydi.json` ile): üçü de GEÇTİ.
  Uzun video: başlık kalıbı `you`, küçük resim `big_number`, tema `bordo`, kanca `you` (salı: versus / murekkep).
- V19: uzun videoda başlıktaki 16 ilk cümlede; 75–105 sn arasında soru var (tahmini 76, 91. sn). Sekiz Short'un
  başlık rakamı ilk ~3 sn'de.
- Short görsel dizileri hem kanal kaydıyla hem birbirleriyle (projeler arası) < 0,6 benzer; aynı gün sırayla
  kaydedildiklerinde de kapıdan geçerler.
- Her sahne `render.still` ile tek kare çizildi (hata yok); taşan etiketler düzeltildi.
- Uzun video tahmini 1.543 kelime (~10,5 dk), 9 bölüm.

## Veri değişikliği

- `gapminder_fasttrack`'e `gdp` sütunu eklendi (Gapminder GDP per capita v32, PPP, 2021 sabit uluslararası $; ülke ve
  dünya). Diğer sütunlar birebir aynı (satır sayısı aynı, fark 0). 2024 ve sonrası projeksiyon: senaryolar 2023'te durur.
- `credit_short` artık "UN WPP 2024 & Gapminder (CC BY 4.0)" (GDP kaynağı da Gapminder).

## Önerilen yayın saatleri (V23 kuralı, 26.12 21:00 TR onayı varsayımıyla)

Kanalda zamanlı videolar 23.12'de paket dallarındaki `yayin-sonucu.json`'dan okundu (Macaristan 27.12, Çin 28.12
14:00 TR varsayıldı). Yayın günü üretim `python -m hat takvim --oner 8` ile yeniden kontrol eder.

| Parça | TR saati |
|---|---|
| Uzun video | Pzt 28.12 03:00 |
| short-1-seven (para) | Sal 29.12 14:00 |
| short-1-britain-coal (enerji) | Çar 30.12 14:00 |
| short-1-china-cities (şehir) | Per 31.12 02:00 |
| short-2-korea-ghana (para) | Per 31.12 14:00 |
| short-2-denmark-wind (enerji) | Cum 01.01 02:00 |
| short-2-india-countryside (şehir) | Cum 01.01 14:00 |
| short-3-two-days (para) | Cmt 02.01 02:00 |
| short-3-greece-coal (enerji) | Cmt 02.01 14:00 |

02:00 TR yuvaları 25–30 Aralık'ta Dünya ek Short'larıyla, 14:00 yuvaları 23–28 Aralık'ta salı paketiyle dolu;
bu yüzden ilk boş Short yuvası 29.12.

## Cuma üretiminde kalan iş

`python -m hat uret v3-money-1800`, `uret v2-energy-1226`, `uret v2-cities-1226`; kalite kapısı (süre, ses, kapak
dHash), 10 dil çeviri + dublaj, `ozgunluk-kaydet`. Para ailesi: açıklamaya "tavsiye değildir" satırı otomatik
girer; Ekrem'in sesli girişi isteğe bağlı (`projects/v3-money-1800/ses/giris.*`).

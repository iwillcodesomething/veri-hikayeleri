# Salı 5.1.2027 paketi (önden hazır, render ve yükleme yok)

Salı 18:47 üretimi konu seçmez; bu üç projeyi üretir. Hazırlık 23.12.2026'da yapıldı; rakamlar o gün veriyle
doğrulandı. Cuma 1 Oca paketinin (`docs/CUMA-PAKETI-2027-01-01.md`, PR #35) üstüne kurulu.

## Konu seçimi

- Uzun video: KONULAR #2 (iş + para, yüksek reklam geliri ailesi). Son üç uzun video para, sağlık, teknoloji; aynı
  aile art arda gelmiyor. 15 Ocak civarı ILO'nun yıllık istihdam raporu çıkıyor (radar takvimi).
- Veri depoda yoktu: Gapminder Systema Globalis'ten haftalık çalışma saati ve çalışılan saat başı GSYH (ILOSTAT)
  eklendi (`gapminder_work`, CC BY 4.0). Saat başı GSYH ücret değildir; metinde "output per hour" diye geçer ve
  çekincelerde söylenir. Lüksemburg ve İrlanda'nın şirket kârlarıyla şişen rakamları açıkça "aykırı" denerek gösterildi.
- Short'lar: iş 2 (uzun videodan) + şehir 2 + güneş 2 (üretim kuralındaki şehir/güneş önceliği). #33–#35'te ve
  kanaldaki önceki Short'larda geçen ülke ve konulara (Çin, Hindistan, Nijerya şehirleri; Pakistan, AB, Brezilya,
  Hollanda, Avustralya, Macaristan güneşi) dokunulmadı: Türkiye ve Mısır şehirleri, Şili ve Vietnam güneşi.
  Kore'nin hikâyesi uzun videonun açık döngüsü olduğu için Short'a konmadı.

## Projeler

| Proje | Parça | Başlık | Vay puanı |
|---|---|---|---:|
| `v3-work-hours` | uzun | The Countries That Work the Least Produce the Most | 3 |
| `v3-work-hours` | short-1-dutch | 30.4 hours a week: the shortest working week of 83 countries | 4 |
| `v3-work-hours` | short-2-usa | Americans work 4.4 hours more a week than Germans. Same output per hour | 4 |
| `v2-cities-0105` | short-1-turkey | Turkey went from 23% urban to 89%. No big country changed faster | 4 |
| `v2-cities-0105` | short-2-egypt | Egypt's cities grew almost 5 times. Its urban share barely moved | 4 |
| `v2-solar-0105` | short-1-chile | Chile now gets 25.1% of its electricity from the sun | 4 |
| `v2-solar-0105` | short-2-vietnam | Vietnam's solar power grew more than 1,000 times in 3 years. Then it stopped | 4 |

Vay puanları `data/vay-puanlari.yaml`'da; altı Short'un hepsi ≥4.

## 23.12'de yapılan kontroller

- `python -m hat dogrula`: üç projede tüm iddialar veriyle tutuyor, kaynağı gösterilmemiş rakam yok.
- `python -m hat ozgunluk`: kanal kaydına 26.12, 29.12 ve 1.1 paketlerinin parçaları eklenmiş varsayılarak (salı
  üretiminde durum bu olacak) üçü de GEÇTİ. Short görsel dizileri önceki 35 Short'a en çok 0,59, paket içinde
  projeler arası en çok 0,56 benzer. Uzun video: başlık kalıbı `statement`, küçük resim `versus`, kanca `versus`,
  tema `murekkep` (önceki iki uzun: two_part/before_after/gunes, question/map/grafit).
- V19: uzun videonun başlığında rakam yok; ilk 30 sn'de 30.4, 45.8, 89.5. 75–105 sn arasında soru (tahmini 88. sn).
  Altı Short'un başlık rakamı ilk ~3 sn'de.
- Her sahne `render.still` ile tek kare çizildi (106 kare, hata yok). Bu sırada bulunan hata (uzun videoda küre
  sahnesinin rakamı kadrajdan taşıyor) ayrı taslak PR #37'de düzeltildi; aynı düzeltme bu dalda da var.
- Uzun video 1.451 kelime (~10 dk), 10 bölüm, açık döngü (2000'den beri haftasını en çok kısan ülke: Kore, −12,8
  saat, saat başı üretimi neredeyse iki katına çıktı) son üçte birde.

## Kod değişikliği

- `hat/factcheck.py`: `span_rank` için `ascending` seçeneği (en büyük düşüş 1. sırada). Test `tests/test_factcheck.py`.
- `data/sources.yaml`: `gapminder_work` veri kümesi; özüt `data/extracts/gapminder_work.csv`.
- `hat/v2/beats.py`: küre sahnesi yatay kadraj düzeltmesi (PR #37 ile aynı).
- `tests/test_sali_0105_paketi.py`: paket 1 uzun + 6 Short, rakamlar ve V19.

## Önerilen yayın saatleri (V23 kuralı; önceki üç paketin önerilen saatleri varsayımıyla)

06–09.01 yuvaları 1 Oca paketinin Short'larıyla dolu; uzun videolar 28.12, 31.12, 03.01 03:00.

| Parça | TR saati |
|---|---|
| Uzun video | Per 07.01 03:00 (02:00 Short'undan 60 dk sonra) |
| short-1-dutch (iş) | Paz 10.01 02:00 |
| short-1-turkey (şehir) | Paz 10.01 14:00 |
| short-1-chile (güneş) | Pzt 11.01 02:00 |
| short-2-usa (iş) | Pzt 11.01 14:00 |
| short-2-egypt (şehir) | Sal 12.01 02:00 |
| short-2-vietnam (güneş) | Sal 12.01 14:00 |

Aynı aile art arda en çok 1. Sonraki cuma (8 Oca) üretiminin Short'ları 13.01'den başlar. Yayın günü üretim
`python -m hat takvim --oner 6` ile yeniden kontrol eder.

## Salı üretiminde kalan iş

`python -m hat uret v3-work-hours`, `uret v2-cities-0105`, `uret v2-solar-0105`; kalite kapısı, 10 dil çeviri +
dublaj, `ozgunluk-kaydet`. İş ailesi: "tavsiye değildir" satırı açıklamada. Üretim rutininin "hazır paketler"
bölümüne 5 Ocak için bu üç proje eklenmeli.

# Salı 5.1.2027 paketi (önden hazır, render ve yükleme yok)

> **Geçerli liste (28.12):** Salı üretimi `v3-work-hours` (uzun + 2 Short) + **`v2-solar-0106`** (2) + **`v2-phones-0101`**
> (2) üretir: 1 uzun + 6 Short. `v2-cities-0105` ve `v2-solar-0105` 1 Ocak'a geçti.
> `v2-solar-0106` yeni: "Poland or China" ve "Germany … still ahead of Pakistan?". Kanalın en çok izlenen kalıbı ülke +
> güneş (Hollanda/Avustralya 87, Macaristan 120). Rakam, içerik ve benzerlik denetimi yeni sırayla geçti.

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
| `v2-cities-0105` | short-1-turkey | Turkey went from 23% urban to 89%. Part of it happened on paper | 4 |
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

## 26.12 ön denetimi (render almadan, 29.12 ve 1.1 paketleriyle aynı kurallar)

Kanal kaydına 26.12 (gerçek), 29.12 ve 1.1 (hazır) paketleri eklenmiş varsayıldı.

- **5,5 sn sınırı:** 11 Short sahnesi sınırda ya da üstündeydi (en uzunu u03, 7,2 sn). Bölündü ya da kısaltıldı.
- **Bölüm açılışları:** w07, w11, w14, w18, w23, w28, w39, w42 artık rakam ya da soruyla açılıyor.
- **Üst üste metin sahnesi:** sondaki 6'lık seri en çok 4'e indi (w41 sayaç).
- **Çekim dizisi benzerliği:** 6 Short da 0,60'ın altında; paket içi projeler arası da ölçüldü.
- **Veriyle düzeltilen ifadeler:**
  - Türkiye Short'u: kentli payı 2012'de %73,8 iken 2016'da %88,1; bu sıçramanın bir kısmı idari. 2012 tarihli 6360
    sayılı Kanun köyleri mahalleye çevirdi (kaynak: dergipark.org.tr, ataunidcd 31371). "Hiçbir büyük ülke daha hızlı
    değişmedi" başlığı bu yüzden "Part of it happened on paper" oldu; kanun hem seslendirmede hem açıklamada.
  - En az çalışanlar: Ruanda'dan sonra Norveç değil Tonga (31,8) geliyor; grafik artık veriden otomatik sıralanıyor.
  - Kore: "verideki her ülkeden çok" → "iki yılın da verisi olan ülkeler içinde" (2000 ve 2024: 40 ülke).
  - "İşin en çok kazandırdığı yer" → "bir saatin en çok ürettiği yer" (saat başı üretim ücret değildir).
  - Hollanda'da tam gün çalışanların haftası hakkında veride olmayan cümle çıktı.
  - Vietnam: "çatılar ve tarlalar bir gecede doldu" cümlesinin depoda kaynağı yoktu; çıktı.
- **Haritalar:** `murekkep` temasında turuncu ile kırmızı ayırt edilmiyordu; çalışma saati haritalarının renkleri değişti.
- Her Short sahnesinin gerçek süresindeki son karesi çizildi ve bakıldı.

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
| short-1-poland-china (güneş) | Cmt 09.01 14:00 |
| short-1-dutch (iş) | Paz 10.01 02:00 |
| short-1-uae (teknoloji) | Paz 10.01 14:00 |
| short-2-germany-pakistan (güneş) | Pzt 11.01 02:00 |
| short-2-usa (iş) | Pzt 11.01 14:00 |
| short-2-bangladesh (teknoloji) | Sal 12.01 02:00 |

Aynı aile art arda en çok 1. Sonraki cuma (8 Oca) üretiminin Short'ları 12.01 14:00'ten başlar. Yayın günü üretim
`python -m hat takvim --oner 6` ile yeniden kontrol eder.

## Salı üretiminde kalan iş

`python -m hat uret v3-work-hours`, `uret v2-solar-0106`, `uret v2-phones-0101`; kalite kapısı, 10 dil çeviri +
dublaj, `ozgunluk-kaydet`. İş ailesi: "tavsiye değildir" satırı açıklamada. Üretim rutininin "hazır paketler"
bölümüne 5 Ocak için bu üç proje eklenmeli.

## 27.12 Short kuralları (FORMAT-V3 §10)

6 Short kısaltıldı (39–65 kelime): en güçlü cevap sona yakın, kapanış tek kısa soru, "link below" yok, `mechanism`
yazılı. Rakam doğrulaması ve çekim dizisi sınırı (< 0,60; önceki paketler sırayla eklenmiş sayılarak) yeniden geçti.
Yukarıdaki sahne adlarından bir kısmı artık yok.

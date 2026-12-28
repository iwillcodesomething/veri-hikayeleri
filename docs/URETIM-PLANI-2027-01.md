# Üretim planı: 13 Ocak 2027'den itibaren günde 3 Short

Kanal sahibinin kararı, 28.12.2026: günde üç Short, 02:00, 14:00 ve 20:00 TR. **Bu bir üretim temposudur; her paketin yayın
onayı ayrıca sorulur.** 12 Ocak'a kadar takvim aynıdır (02:00 ve 14:00). Yuvalar kodda: `hat/takvim.py`, `YUVALAR_TR`.

## Paketler ve yuvalar

| Üretim | Short | Doldurduğu yuvalar (TR) | Durum |
|---|---:|---|---|
| Sal 29.12 | 6 | 03.01 02:00 – 05.01 14:00 | Hazır, değişmedi |
| Cum 01.01 | 7 | 06.01 02:00 – 09.01 02:00 | Hazır, değişmedi |
| Sal 05.01 | 6 | 09.01 14:00 – 12.01 02:00 | Hazır, değişmedi |
| **Cum 08.01** | **9** | 12.01 14:00 – 15.01 20:00 (15.01 02:00 dolu) | Büyüme burada başlar; senaryo yok |
| Sal 12.01 | 9 | 16.01 02:00 – 19.01 14:00 (17.01 ve 19.01 02:00 dolu) | Senaryo yok |
| Cum 15.01 | 9 | 19.01 20:00 – 22.01 20:00 (21.01 02:00 dolu) | Senaryo yok |
| Sal 19.01 | 11 | 23.01 02:00 – 26.01 14:00 | Senaryo yok |
| Cum 22.01 | 10 | 26.01 20:00 – 29.01 20:00 | Senaryo yok |

Sonraki haftalar aynı düzen: salı 11 (cumartesi 02:00 – salı 14:00), cuma 10 (salı 20:00 – cuma 20:00), toplam 21. Her
pakette bir uzun video sürer. Dolu yuvalar planlı dört nüfus Short'udur: 15, 17, 19 ve 21 Ocak 02:00; yerleri değişmez.

Büyüme 5 Ocak'ta değil 8 Ocak'ta başlar: 5 Ocak paketinin altı Short'u 12 Ocak 02:00'ye kadar olan ikili takvimi tam
doldurur. İlk üç paket 9 Short'tur, çünkü dört yuva zaten dolu; tam boy 19 Ocak'ta başlar.

**Pay:** yükleme üretimin ertesi akşamı. Üretimden ilk yuvaya: 8 Ocak paketi 3,8 gün, salı paketleri 3,3 gün, cuma paketleri 4
gün. Onay iki günden çok gecikirse ilk yuva boş kalır.

## Hazır ve eksik senaryolar

- 5 Ocak'a kadar hepsi hazır: 19 Short, 3 uzun video.
- Yedekte `v2-fertility-1229` (nüfus, 3 Short).
- **8–22 Ocak arasındaki beş paket için 48 Short ve 5 uzun video senaryosu gerekiyor; hazır olan yalnız yedekteki 3 Short.**
  Güneş tutarsa eksik 48, tutmazsa 45. İlk iş 8 Ocak paketi: 9 Short + 1 uzun.

## Konu dağılımı: 8 Ocak güneş sonucuna bağlı

Kural `docs/SALI-PAKETI-2026-12-29.md`: 3–5 Ocak'taki güneş Short'larının ilk 48 saat ortancası ≥ 75 ve sağlığınkinin en az 1,5
katı mı? Sayılar 7 Ocak 14:00'te tamamlanır; karar 8 Ocak sabah, üretim 18:47.

| Paket | Güneş tutarsa | Tutmazsa |
|---|---|---|
| Cum 08.01 (9) | uzun videodan 3, güneş/enerji 5, şehir 1 | uzun videodan 3, nüfus 3 (yedekteki hazır paket), şehir 2, güneş 1 |
| Sal 12.01 (9) | uzun videodan 3, güneş/enerji 4, şehir 2 | uzun videodan 3, şehir 2, para 2, enerji 2 |
| Cum 15.01 (9) | uzun videodan 3, güneş/enerji 5, şehir 1 | uzun videodan 3, para 2, şehir 2, teknoloji 2 |
| Sal 19.01 (11) | uzun videodan 3, güneş/enerji 5, şehir 3 | uzun videodan 3, şehir 3, enerji 3, para 2 |
| Cum 22.01 (10) | uzun videodan 3, güneş/enerji 5, şehir 2 | uzun videodan 3, para 3, şehir 2, teknoloji 2 |

- **İki durumda da gereken:** 8 Ocak uzun videosu ile 3 Short'u, 1 şehir ve 1 güneş Short'u. Bunlar 8 Ocak'tan önce yazılır;
  sonuç belli olunca güneş tutarsa 4 güneş/enerji Short'u, tutmazsa 1 şehir Short'u eklenir.
- Aynı konudan art arda en çok 3 Short; uygulamada konular dönüşümlü dizilir. Yarısı güneş olan pakette ülke tekrar etmez.
- Nüfus Short'ları yan yana gelmesin diye yedekteki üç Short 15 Ocak 02:00'nin hemen önüne ve arkasına konmaz.
- Uzun video konusu günlük ölçümden ve KONULAR.md'den seçilir; verisi hazır adaylar önce.

## Süren denemeler

- **8 Ocak (güneş–sağlık):** 3–5 Ocak Short'larına bakar; üçüncü yuvadan önce biter, etkilenmez.
- **19 Ocak (FORMAT-V3 §10):** kalma ve izleme yüzdesine bakar, günlük Short sayısına değil. 13 Ocak'tan sonraki Short'lar
  sayılır ama 12 Ocak'a kadarkiler ayrıca da yazılır; ikisi ters düşerse karar 12 Ocak'a kadarkilere göredir.
- **Üçüncü Short'un kendi sonucu:** 20 Ocak ve 27 Ocak, `docs/HEDEFLER.md` A12.

## Üretim yükü

| Üretim | İş | Süre |
|---|---|---|
| 22.12 | senaryo + 1 uzun + 6 Short | 2 sa 14 dk; dublaj ertesi gün 14:05'e kadar |
| 26.12 | senaryo ve çeviri hazır, 1 uzun + 8 Short | 1 sa 23 dk; dublaj aynı gece 00:08'e kadar, bir düzeltme ertesi sabah |

Tahmin: senaryosu hazır 9–11 Short'luk paket yaklaşık 1,5–2 saat; senaryosu da o akşam yazılırsa 3 saat ve üzeri. Video kısmı
hazır senaryoyla tek oturumda biter, dublajla birlikte bitmez. Bu yüzden iş üçe bölünür:

1. **Senaryo, üretimden en az bir gün önce:** yazım, rakam doğrulama, benzerlik ve içerik denetimi, 10 dil çeviri; render yok.
2. **Üretim, salı ve cuma 18:47:** önce Short'lar (yuvası yakın olandan), sonra uzun video; kalite kapısı, teslim ve tek onay
   mesajı. Sabit yorum metinleri de aynı mesajda.
3. **Dublaj, videolar bitince ayrı:** GitHub Actions'ta sürer, teslimi ve onayı bekletmez.

Oturum yarıda kalırsa biten Short'lar teslim edilir, kalan sonraki oturumda aynı klasöre eklenir.

## Yükleme kotası

Short başına yaklaşık 1.250 birim (küçük resim + 3 dilde altyazı), uzun video 4.450. Haftada 21 Short + 2 uzun ≈ 35.000; günlük
sınır 10.000, haftada 70.000. 11 Short + 1 uzunluk paket kuyrukta 2–3 gün sürer; kuyruk yakın yuvadan başlar.
Kalan 8 dilin altyazısı Short başına 3.200 birim daha: artan kota haftada en çok 8–9 Short'a yeter, 21'ine yetmez.

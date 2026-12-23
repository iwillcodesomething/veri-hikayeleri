# Curvelore yol haritası V12–V18

V1–V11 tamam (`docs/YOL-HARITASI-V10.md`, V11 dublaj). Bu harita üretimi ve yüklemeyi sağlamlaştırır, sonra
kanalın gerçek verisiyle formatı ölçer ve 4 haftalık karara hazırlar. Kurallar V10 haritasıyla aynı: harici API yok
(yalnız kanalın YouTube Data + Analytics API'si), kanala otomatik yazma yok (`--gercek` + Ekrem'in onayı), her
sürüm ayrı dal + taslak PR (bir öncekinin üstüne yığılı), testler yeşil.

**Veri kuralı (V14–V17):** veri yetersizse araç bunu açıkça yazar ve sayı üretmez. Eşikler araçların içinde sabittir;
"veri yetersiz" bir sonuçtur, hata değildir.

| Sürüm | Ne | Kabul ölçütü | Komut |
|---|---|---|---|
| **V12** Kota farkında yayın kuyruğu | Onaylı paket öğeleri `kuyruk.json`'a girer; her video adım adım (video → altyazılar → küçük resim) yürür. Tahmini harcama defteri sığmayacak adımı hiç denemez; `quotaExceeded` gelince kalan iş bir sonraki kota sıfırlanmasına (Pasifik gece yarısı) ertelenir. Kaçan yayın zamanı tam gün kaydırılır. | `quotaExceeded` sonrası iş ertesi güne kayar; aynı gün yeniden çalıştırma istek göndermez; ertesi gün yalnız eksikler yüklenir; paket sonucu, kuyruk kaydı ve kanal başlığı üçlü denetimiyle çift yükleme olmaz (testte sahte kota sayacıyla). | `python -m hat kuyruk ekle|durum|calistir|dallar|iptal` · iş akışı "Yayin kuyrugu" |
| **V13** Ön kontrol | Üretim ve yükleme öncesi: GitHub erişimi (oturum, depo, paket dalı), dal, ses modeli, disk, ffmpeg, Python paketleri, YouTube sırları. Her sorun için tek satırlık çözüm. | 22 Aralık sabahki "GitHub oturumu geçersiz" hatası testte yakalanır (git'in gerçek hata metinleriyle). | `python -m hat onkontrol uretim|yukleme` |
| **V14** Short tutma deneyi | Eski ve yeni format Short'larının ortalama izlenme yüzdesi; yazılı karar kuralı (en az 5 Short ve 3 günlük olgunluk; hedef ≥ %50). | Veri yoksa "veri yetersiz" der; kural testte örnek veriyle her dalda doğru kararı verir. | `python -m hat short-deney` |
| **V15** Uzun video tutma | Senaryo/altyazı denetimi: ana rakam ilk 30 sn'de, 75–105 sn arasında yeniden kanca. Ölçüm: ortalama izlenme ≥ %25, 30. ve 90. saniyede kalan izleyici. | Kalite kapısı kuralı testte; ölçüm veri yoksa "veri yetersiz". | `python -m hat uzun-tutma` |
| **V16** Dil getirisi | Ülke → dil eşlemesiyle yerelleştirilmiş videolarda her dilin izlenme payı; dublaj işlerinin süre/kısaltma maliyeti; dil başına tut/bırak önerisi. | Veri yoksa "veri yetersiz"; eşleme ve öneri kuralı testte. | `python -m hat dil-getirisi` |
| **V17** "Vay be" puanı kalibrasyonu | Üretimde verilen 1–5 puanın gerçek izlenme ve tutmayla ilişkisi (sıra korelasyonu, puan kovası tablosu), eşik önerisi. | En az 8 puanlı yayımlanmış video yoksa "veri yetersiz"; korelasyon testte. | `python -m hat vay-kalibre` |
| **V18** 4 haftalık karar raporu | ~19 Ocak için tek sayfa: YPP ilerlemesi, büyüme, V14–V17 sonuçları ve her karar için yazılı kural (sürdür / değiştir / bırak). | Şablon örnek veriyle eksiksiz dolar; eksik veri "veri yok" yazılır. | `python -m hat karar-raporu` |

## Durum

| Sürüm | Dal | PR |
|---|---|---|
| V12 | `v18/v12-kuyruk` | #21 (taslak) |
| V13 | `v18/v13-onkontrol` | #22 (taslak) |
| V14 | `v18/v14-short-deney` | #23 (taslak) |
| V15 | `v18/v15-uzun-tutma` | #24 (taslak) |
| V16 | `v18/v16-dil-getirisi` | #25 (taslak) |
| V17 | `v18/v17-vay-kalibre` | #26 (taslak) |
| V18 | `v18/v18-karar-raporu` | #27 (taslak) |
| V19 | `v18/v19-senaryo-rakam` | #28 (taslak) |
| V20 | `v18/v20-saat-plani` | #29 (taslak) |
| V21 | `v18/v21-radar-aile` | #30 (taslak) |
| V22 | `v18/v22-takvim` | #31 (taslak) |
| V23 | `v18/v23-yuva-oner` | taslak |

Birleştirme önerisi: sırayla #21 → … → V18; her PR bir öncekinin üstüne yığılıdır, en alttaki main'e alınınca bir
sonrakinin tabanı main'e çevrilir. Haftalık rapor iş akışındaki yeni adımlar main'e girdikten sonraki ilk pazartesi
çalışır.

## V19–V22 (22.12.2026 gecesi eklendi)

Ekrem'in "beklemeden geliştirmeye devam" isteğiyle; aynı kurallar, her sürüm V18'in üstüne yığılı taslak PR.

| Sürüm | Ne | Kabul ölçütü | Komut |
|---|---|---|---|
| **V19** Senaryoda başlık rakamı | V15 kurallarını render öncesine taşır: senaryodan tahmini zamanlama (~150 kelime/dk × hız) ile başlık rakamı ilk 30 sn'de mi, 75–105 sn arasında kanca var mı; Short başlığındaki rakam ilk ~3 sn'de mi. `hat ozgunluk`'ta uyarı. | Sağlık videosunun gerçek senaryosu, gerçek altyazıyla aynı sonucu veriyor (45 ilk 30 sn'de yok; kanca 83. sn, altyazıda 77.). | `python -m hat ozgunluk <id>` |
| **V20** YPP saat planı | Uzun video izlenme saatinin haftalık hızı, 12 ayda eşiğe gereken hız ve üç kaldıraçla senaryolar (haftalık uzun video, izlenme/video, ortalama izleme süresi); uzun videolara trafiğin nereden geldiği (Shorts, arama, öneri). | Veri yoksa "veri yetersiz"; hesap testte. | `python -m hat saat-plani` |
| **V21** Konu radarı: aile performansı | Radar puanına kanalın kendi verisi eklenir: konu ailesi başına günlük izlenme (videolar başlık/projeyle aileye eşlenir). | Veri yoksa ağırlık değişmez; testte. | `python -m hat radar` |
| **V23** Yuva önerisi | Yeni paketin N Short'u için boş 02:00/14:00 yuvaları; çakışma ve 3'lü konu serisi kuralına uyar. | Dolu yuva atlanır, seriyi bozan yuva önerilmez (testte). | `python -m hat takvim --oner N --aile X` |
| **V22** Yayın takvimi denetimi | Önümüzdeki 14 günün zamanlanmış videoları (kanal + kuyruk): aynı saate iki video, boş gün, aynı konudan art arda 3'ten fazla Short. Salt okunur. | Çakışma, boşluk ve seri testte; ağ yoksa yalnız kuyrukla çalışır. | `python -m hat takvim` |

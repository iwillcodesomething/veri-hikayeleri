# Curvelore yol haritası V1–V10

Amaç: kanalı her hafta biraz daha az elle yürütülen, ölçerek öğrenen ve YouTube İş Ortağı Programı'na (YPP) daha hızlı
yaklaşan bir hatta çevirmek. Her sürüm ayrı dal ve taslak PR'dır (bir öncekinin üstüne yığılır); main'e birleştirme
Ekrem'in onayıyla olur. Tahminler "tahmin" diye işaretlidir; hiçbir sürüm izlenme ya da gelir garantisi vermez.

Değişmeyen kurallar (her sürüm için):
- **Harici API yok.** Yalnız kurulu YouTube Data API v3 + YouTube Analytics API ve açık veri dosyaları (git ile).
- **Kanala otomatik yazma yok.** Yazan her komut varsayılan olarak deneme (dry-run) çalışır; gerçek yazma için
  `--gercek` gerekir ve yalnız Ekrem'in "yayınla / uygula" onayından sonra sohbetteki oturum çalıştırır.
- **Para harcama, yeni hesap yok.** Kod, ses, müzik ve efektler bu depoda üretilir (CC0).
- **Gizli mizah-duygu deposundaki metin bu açık depoya kopyalanmaz** (`hat beceriler` çalışma anında okur).
- Kalite kapısı, özgünlük kapısı ve rakam doğrulama bozulmaz; her sürümün testleri yeşil olmadan PR açılmaz.

| Sürüm | Ne | Kabul ölçütü | Etki (tahmin) |
|---|---|---|---|
| **V1** İzlenme eğrisi analizi | Her video için Analytics `audienceWatchRatio` + `relativeRetentionPerformance` eğrisi (`elapsedVideoTimeRatio`); ilk 30 sn / Short ilk 3 sn tutma, en sert düşüşler, düşüşün denk geldiği bölüm ve cümle (paketteki SRT ve bölümlerden). Bulgular **kurallara** çevrilir (`tutma-kurallari.md`), haftalık üretim bir sonraki senaryoda bu kuralları okur. | `python -m hat tutma` sahte API ile testte; veri yoksa "henüz veri yok" der, çökmez. Haftalık rapor iş akışı eğri raporunu da `raporlar` dalına yazar. | Ortalama izleme süresinde birkaç puanlık artış; 4.000 saate giden yolu kısaltır. |
| **V2** Başlık + küçük resim varyantları | Her uzun video için 3 başlık ve 3 küçük resim (farklı kalıp: büyük rakam / karşılaştırma / soru). Başlıklar yerel kurallarla (uzunluk, rakam, abartı sözcüğü, önceki başlıklara benzerlik) ve varsa `hat viral` puanıyla sıralanır. Studio "Test & Compare" için hazır klasör + kısa rehber. | `python -m hat varyant <id>` 3+3 dosya üretir; küçük resimler birbirinden ve önceki videolardan dHash ile yeterince farklı. | Tıklanma oranında artış (Studio ölçer). |
| **V3** Konu radarı | `data/radar.yaml`: açık veri setlerinin yayın takvimleri (BM nüfus, IMF, Ember, WHO, OECD…) ve kaynak depoların son değişikliği (git ls-remote, API değil). Konu adayları; aile gelir ağırlığı, tazelik, verinin hazır olması, daha önce yapılmamış olmasıyla puanlanır. | `python -m hat radar` → `build/radar.md` + KONULAR.md'ye eklenecek satırlar; internet yoksa takvimle çalışır. | Yeni veri çıktığı hafta konu seçmek; arama trafiği. |
| **V4** Kanal düzeni | Konu ailesine göre oynatma listeleri, sabitlenmiş yorum taslağı, bitiş ekranı/kart kontrol listesi (API'de yok → Studio adımları), Short→uzun bağlantı denetimi. Oynatma listesi kurma/güncelleme komutu varsayılan deneme. | `python -m hat duzen` planı yazar, `--gercek` olmadan tek istek göndermez (test). | Oturum süresi; videodan videoya geçiş. |
| **V5** Çok dilli | Senaryoya `translations:` (es, pt) alanı; çeviriyi üretim oturumu yazar, hat **rakamların aynı kaldığını** doğrular, İngilizce zamanlamayla İspanyolca/Portekizce SRT üretir, yerelleştirilmiş başlık/açıklama (`localizations`) yükleme gövdesine girer. Ayrı ses kanalı API'de yok → yalnız yerel TTS ile ses dosyası (isteğe bağlı) ve Studio adımı. | `python -m hat ceviri <id>` testte; rakamı değişmiş çeviri kapıdan geçmez. | Yeni dillerden arama ve öneri trafiği. |
| **V6** Topluluk ve yorumlar | Her video için topluluk gönderisi ve anket taslağı (verideki bir rakamı tahmin ettiren), sabit yorum, yorumlara cevap taslakları (yorumlar salt okunur okunur; soru / düzeltme / övgü / istenmeyen ayrımı). Hiçbir şey gönderilmez. | `python -m hat topluluk <id>` ve `--yorumlar`; testte sahte API. | Etkileşim; abone dönüşümü. |
| **V7** Ses kalitesi | Müziği anlatımın altında otomatik kısma (ducking), −14 LUFS ses normalizasyonu, anlatıma hafif EQ, kodla üretilen yeni CC0 efektler (geçiş, sayaç tıkı). | Ses düzeyi testi: çıktı −14 ±1 LUFS, anlatım sırasında müzik ≥ 12 dB altta. | Erken çıkışlarda azalma (tahmin). |
| **V8** Eski videoları tazeleme | Yayımlanmış her video için veri kaynağı değişti mi (git ls-remote / manifest) ve iddia rakamları yeni veriyle hâlâ tutuyor mu; tutmuyorsa açıklama güncellemesi ve sabit yorum taslağı. Güncelleme komutu varsayılan deneme. | `python -m hat tazele` raporu; testte değişen veriyle örnek. | Eski videoların aramada güncel kalması. |
| **V9** Uzun videodan Short kesme + haftalık plan | Uzun videodan rakamlı, tek başına anlaşılır 5–6 parça seçilir, 1080×1920'ye çevrilir (bulanık arka plan + altyazı), ≤ 59 sn; yayın takvimi `haftalik-plan.md` (TR 02:00–04:00, uzun video önce). Tek onayla `hat yayinla` komutu verilir; zamanlamayı Ekrem'in onayıyla sohbet oturumu yapar. | `python -m hat kes <id>` testte kısa bir örnek videoyla; plan dosyası tutarlı. | Haftada 5–6 ek Short, aynı üretim maliyetiyle. |
| **V10** Kanal paneli | Tek sayfalık statik HTML: abone, izlenme, YPP eşiğine ilerleme (saat + abone), son videoların tutması, üretim durumu (hazır / zamanlanmış / yayında), konu radarının ilk 3'ü. Haftalık rapor iş akışı `raporlar` dalına `panel.html` yazar. | `python -m hat panel` örnek veriyle HTML üretir; dış kaynak (CDN, yazı tipi) yok. | Kanalın durumunu tek bakışta görmek. |

## Durum (21 Aralık 2026 gecesi)

| Sürüm | PR | Komut |
|---|---|---|
| V1 | #8 | `python -m hat tutma` |
| V2 | #9 | `python -m hat varyant <id>` |
| V3 | #10 | `python -m hat radar` |
| V4 | #11 | `python -m hat duzen [--gercek]` |
| V5 | #12 | `python -m hat ceviri <id> --dizin <paket>` |
| V6 | #13 | `python -m hat topluluk <id>`, `python -m hat yorumlar` |
| V7 | #14 | (üretimde kendiliğinden) |
| V8 | #15 | `python -m hat tazele`, `python -m hat tazele-uygula [--gercek]` |
| V9 | #16 | `python -m hat kes <id> --dizin <paket> --zaman <TR>` |
| V10 | #17 | `python -m hat panel --rapor <klasör>` |

## Sıra ve bağımlılık

V1 → V2 → … → V10 yığılı dallardır (`v10/v1-tutma`, `v10/v2-varyant`, …). Birleştirme önerisi: sırayla, her biri
yeşilse. V1 ve V10 haftalık rapor iş akışını değiştirir; bu değişiklik main'e birleşince pazartesi raporundan itibaren
çalışır.

## Bilinen sınırlar

- Gösterim sayısı ve tıklanma oranı (CTR), Shorts'taki "kaydırmak yerine izleyenler" ve Test & Compare sonucu
  Analytics API'de yok; yalnız Studio'da.
- Bitiş ekranı, kartlar, topluluk gönderisi ve çok dilli ses kanalı için herkese açık API yok; bunlar için hat
  hazır metin ve Studio adımı verir.
- Yeni kanalda Analytics verisi 2–3 gün gecikmeli ve ilk haftalarda eğri verisi az olacak; V1 kuralları veri
  biriktikçe anlam kazanır.

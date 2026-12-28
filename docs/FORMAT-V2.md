# Format V2 — kaydırmayı durduran veri videoları

**Neden:** Pilotlar doğruydu ama sakindi. Short'larda grafik ekranın küçük bir kısmını kaplıyordu, her sahne yavaşça kararıp açılıyordu, müzik yoktu, ilk saniyelerde rakam yoktu ("The year we became urban" başlık kartıyla açılıyordu). Kaydıran izleyici ilk 1–2 saniyede karar verir; V2 bu saniyeleri hedef alır.

**Değişmeyen tek şey:** Her rakam veriden gelir. Kalite kapısı (bkz. `docs/KALITE-KAPISI.md`) V2'de de üretimi durdurur.

## 1. Araştırma özeti

Kaynaklar: [OpusClip – Shorts hook formulas](https://www.opus.pro/blog/youtube-shorts-hook-formulas), [OpusClip – ideal Shorts length & retention](https://www.opus.pro/blog/ideal-youtube-shorts-length-format-retention), [vidIQ – Shorts views](https://vidiq.com/blog/post/get-more-views-youtube-shorts/), [ShortsFast – geography channel formats](https://shortsfast.com/blog/geography-youtube-channels-best-examples-by-format/); ayrıca büyük veri/harita kanallarının (RealLifeLore, The Economist Shorts, Gapminder/Hans Rosling tarzı animasyonlar, bar race kanalları) ortak kalıpları.

Dürüst not: Bu sayfalardaki yüzdelerin çoğu (ör. "altyazı izlenmeyi %15–25 artırır") kaynaksız yazar deneyimidir. Kural olarak alıyoruz ama doğrulamayı **kendi YouTube Studio verimizle** yapacağız (bkz. §9).

Ortak bulgular:
- Karar 1–2 saniyede verilir; kanca 2–2,5 saniyede bitmeli. Selamlama, bağlam, "bugün size…" yok.
- İlk kare tek başına küçük resim gibi çalışmalı: yüksek kontrast, tek büyük öğe, hareket.
- Rakamlı somut vaat ("100 kişi → 13 torun") soyut konudan ("nüfus düşüşü") iyi çalışır. Sorulan soru videoda cevaplanmalı.
- Yüksek performanslı Short'larda kesme 2–4 sn'de bir; hikâye anlatan formatlarda 5–7 sn'de bir yeni vuruş.
- Short'ların büyük kısmı sessiz izlenir: büyük, kalın, kelime kelime yanan altyazı şart.
- 35–45 sn eğitici içerik için iyi aralık; 45 sn sonrası düşüş hızlanıyor.
- Döngü: son cümle ilk kareye bağlanırsa tekrar izlenme artar.

## 2. Kanca kuralları (ilk 3 saniye)

1. **İlk karede rakam.** Video siyah ekran veya başlık kartıyla açılmaz; ilk kare videonun en şaşırtıcı sonucunu gösterir (ör. `100 → 13 grandchildren`).
2. **Uzun videoda sonuç önce, açıklama sonra.** Kanca cümlesi videonun vardığı yeri söyler; sonraki vuruşlar "nasıl" sorusunu cevaplar. **Short'ta 28.12.2026'dan beri tersi (deneme):** ilk karede soru ve bir rakam, cevap ikinci yarıda (FORMAT-V3 §11).
3. **Rakam 2,5 sn içinde ekranda durur.** Kalite kapısı ilk vuruşun `delay + anim` süresini ölçer.
4. **Giriş konuşması yasak:** "Hi / Welcome / Today / In this video / Let's…" ile başlayan ilk cümle kapıdan geçmez.
5. **İzleyiciye dokunsun.** Rakamı insan ölçeğine çevir: yüzde yerine "100 kişiden 13'ü", milyar yerine "her hafta 1,25 milyon".

## 3. Tempo

- **Her çekim 2–5 sn**, kapı sınırı 5,5 sn (son kart hariç). Uzun cümle iki vuruşa bölünür.
- **Sert kesme.** V1'deki kararma/açılma geçişleri kaldırıldı. Her kesmede 0,15 sn "snap zoom" + 3 karelik hafif beyaz flaş + whoosh.
- **Durgun kare yok.** Her vuruşta kamera yavaşça içeri iter (%3); sayılar sayar, çizgiler çizilir, insanlar söner.
- Anlatım arası boşluklar: cümle arası 0,10 sn, vuruş arası 0,05 sn (V1: 0,28 / 0,55 sn). Görüntü yeni cümleden 0,06 sn önce keser.
- Hedef süre 35–50 sn; kapı sınırı 60 sn.

## 4. Görsel dil (`hat/v2/beats.py`)

| Tür | Ne yapar | Ne zaman |
|---|---|---|
| `people` | 100 kişilik ızgara, kişiler tek tek söner; büyük sayaç | Oranları insan ölçeğine çevirmek, kanca |
| `counter` | Dev rakam sayar ve "güm" diye oturur | Tek, çarpıcı bir değer |
| `globe` | Dünya döner, ülkeye yaklaşır, ülke kırmızı yanar, nabız halkası | "Nerede?" sorusu, coğrafi bağlam |
| `rank` | Yarışan yatay çubuklar, bir ülke kırmızı | Karşılaştırma, "en düşük / en yüksek" |
| `line` | Çizgi hızla kendini çizer, değer çizginin ucunda; arka planda dev yıl; projeksiyon kesikli; eşik çizgileri | Zaman içindeki çöküş/yükseliş |
| `line` + `ticker` | Üstte dev, akan sayaç (ör. 51,7M → 21,8M) | Projeksiyonlar |
| `slam` | Kelimeler satır satır ekrana çarpar, kamera sarsılır | Duygusal vuruş ("58% OF THE COUNTRY GONE") |
| `endcard` | Kanal adı, slogan, nabız atan FOLLOW | Kapanış |

Tasarım kuralları:
- Görsel bölge dikey ekranın %15,5–%62,5'i; altyazı %70,5'te; alttaki %20 YouTube arayüzüne bırakılır (başlık, kanal adı, düğmeler).
- Yazı boyları: ana rakam 230–330 px, altyazı 92 px, etiket 64–70 px (1080 px genişlik). V1'de grafik başlığı 50 px'ti ve grafik ekranın ~%16'sını kaplıyordu; V2'de grafik genişliğin %75'ini kaplar.
- Renk: koyu zemin, tek vurgu rengi kırmızı (kötü haber / hedef ülke), sarı (rakam), yeşil (eşik / iyi). Bir karede en fazla 3 renk.
- Aynı görsel tür art arda en fazla 4 kez (yalnız tek bir animasyonun devamıysa, ör. 100 → 36 → 13 → 5). En az 5 farklı tür (30 sn altındaki Short'larda 4).

## 5. Altyazı

- 1–3 kelime, en fazla 18 karakter, büyük harf, siyah kontur. Rakam içeren kelimeler ve `caption_emphasis` listesindekiler sarı.
- Kelime zamanları cümle sesinin içinde, kelimelerin konuşulan uzunluğuna göre tahmin edilir (Kokoro cümle düzeyinde ses verir). Hata en fazla birkaç yüz ms; kapı cümle başlarını konuşma başlangıcıyla karşılaştırır (≤ 0,25 sn).
- SRT dosyası da paketle gelir (YouTube otomatik altyazısı yerine yüklenebilir).

## 6. Ses ve müzik

- **Anlatıcı:** Kokoro-82M yerel, `am_puck`, hız 1,12. Seçim ölçümle yapıldı: aynı cümle 10 sesle üretildi, perde değişkenliği ölçüldü. `am_puck` 6,1 yarım ton (en canlı); pilotlardaki `af_heart` 4,8. Dış API yok, model yerelde çalışır.
- **Müzik:** `hat/v2/audio.py` sinüs dalgaları ve tohumlu gürültüden üretir: Re minör (i–VI–III–VII) pad, 8'lik sub bas, dört vuruş kick, hi-hat, 100 BPM. Konuşma sırasında müzik otomatik kısılır (sidechain, −9 dB). Senaryo `music.drop_beats` ile dönüş anında davulları susturabilir.
- **Efektler:** whoosh (her kesme), impact (açılış ve slam satırları), riser (dönüşten önce) — hepsi kodla üretilir.
- **Lisans:** Hiçbir örnek, kayıt veya üçüncü taraf müziği yok. Üretilen ses bu deponun kendi eseridir ve CC0 1.0 (kamu malı) olarak işaretlenir. Bu, Content ID çakışması riskini sıfırlar. Kapı bu kaydı kontrol eder ve açıklamaya yazar.
- Toplam ses −14 LUFS'a normalize edilir.

## 7. Başlık ve küçük resim

- **Başlık = kanca.** İlk 40 karakter tek başına anlaşılmalı. Örnek: `South Korea is disappearing: 100 people, 13 grandchildren`.
- **Güçlü fiil yalnız veriyle.** "Disappearing", "running out", "collapse" gibi kelimeler ancak (a) ilk 3 sn'de bunu gösteren rakam ekrandaysa ve (b) `title_basis` alanında bu kelimeyi destekleyen doğrulanmış iddialar listelendiyse kullanılır. Kapı her başlık ifadesinin dayanağını arar.
- **Yasak:** Videoda olmayan bir şeyi vaat eden başlık, "SHOCKING", "you won't believe", soru işaretiyle gizlenen iddia, siyaset, finansal tavsiye.
- **Küçük resim:** Tek dev rakam veya tek dönüşüm (`100 → 13`), en fazla 4 kelime üst yazı, kırmızı/sarı vurgu, yüz yok. Short'lar için kanca vuruşunun son karesinden otomatik kapak (`build/<id>/<short>-kapak.png`); Studio'da "Kapak seç" ile bu kare seçilir veya yüklenir.

## 8. Dürüstlük kuralları (V2'de sıkılaştı)

- Basitleştirmeler açıklamada yazılır (ör. "100 → 13 hesabı 2023 oranını sabit tutar, ölümleri ve göçü yok sayar").
- "En düşük / en yüksek" iddiaları `rank` + `strict: true` ile kontrol edilir (eşitlik varsa 1. sayılmaz) ve karşılaştırma kümesi yazılır (ör. yalnız BM üyesi ülkeler; Hong Kong da 0,72, açıklamada belirtildi).
- Rakamsız ama ölçülebilir ifadeler (`about three times`, `nearly doubles`, `one lifetime`) `assert` iddiasıyla aralık olarak doğrulanır.
- Projeksiyon her zaman "the UN projects" diye söylenir ve grafikte kesikli çizilir.

## 9. Yayın sırası: önce Shorts

1. Her konudan **önce 1 güçlü Short** (kanca testi). 24–48 saat sonra Studio'da bak: "Kaydırmak yerine izleyenler" ≥ %70 ve ortalama izlenme ≥ %70 ise konu uzun videoya alınır.
2. Uzun video Short'un kancasıyla açılır; Short açıklamasına uzun videonun bağlantısı eklenir ("İlgili video" alanı).
3. Kalan 2 Short uzun videonun yayınından sonraki 2 güne yayılır.
4. Haftalık ölçüm: her Short için ilk 3 sn tutma, ortalama izleme yüzdesi, tekrar izleme. Kanca formülleri bu verilerle güncellenir.

## 10. Senaryo nasıl yazılır (V2)

`projects/<id>/script.yaml` içinde `format: v2` yazılır; her `segment` bir vuruştur (tek cümle önerilir). Örnek: `projects/v2-korea/script.yaml`.

```
python -m hat dogrula v2-korea     # her rakam veriyle kontrol
python -m hat uret v2-korea --taslak   # 540×960 hızlı önizleme (~1 dk)
python -m hat uret v2-korea        # 1080×1920 son çıktı + kapak + kapı + yükleme metni (~3 dk, 4 çekirdek)
```

Çıktılar: `build/<id>/render/<short>.mp4`, `<short>-kapak.png`, `<short>-yukleme-metni.txt`, `<short>.srt`, `kalite-kapisi.md`, `onizleme-kareler.jpg`.

## 11. Uzun video (8–12 dk)

Aynı ses, müzik, görsel dil ve kalite kapısı; tempo uzun izlemeye göre ayarlı.

- **Kanca:** İlk cümlede videonun vardığı rakam, 2,5 sn içinde ekranda (ör. `10.29 billion`). Giriş konuşması yok.
- **Her cümle yeni çekim.** Bir sahne (grafik, harita) birkaç cümle sürebilir ama her yeni cümlede sert kesme olur: kamera başka bir çerçeveye (yakın, sola/sağa kaymış, geniş) atlar. Kapı en uzun çekimi ölçer (≤ 5,5 sn). Uzun cümleler bölünür.
- **Sahne değişiminde** whoosh + flaş yok (Short'lara göre daha sakin), yalnız snap zoom; bölüm içinde sahne değişimi yaklaşık her 2–4 cümlede bir.
- **Bölümler:** En az 5, ilki 0:00, her biri ≥ 10 sn (YouTube bölüm kuralları). Her bölümün ilk cümlesi **yeniden kanca**dır: bir rakam ya da soru ("Is anywhere already shrinking? Yes. 43 countries…"). Kapı kontrol eder.
- **Görsel çeşitliliği:** En az 6 tür; aynı tür art arda en fazla 4.
- **Uzun videoya özel görseller:** `map` (dünya haritası, ülkeler değere göre doğudan batıya dolar, lejant), `shares` (kıtaların dünya nüfusundaki payı, yıl yıl), `milestones` (zaman çizelgesi; milyarlar, zirve yılları).
- **Altyazı:** Uzun videoda ekrana yakılmaz; SRT dosyası paketle gelir (Studio'da yüklenir). Short'larda yakılır.
- **Anlatım hızı:** `long_speed` (varsayılan Short hızıyla aynı); deneme videosunda 1.0, Short'larda 1.12.
- **Kapı (uzun):** süre 8–12 dk, 1920×1080, −14 LUFS, senkron ≤ 0,25 sn, küçük resim 1280×720 < 2 MB, başlık ≤ 100 karakter, bölüm ve yeniden kanca kontrolleri.

Örnek proje: `projects/v2-earth-peak` (1 uzun video + 3 Short, tek senaryo dosyası).

## 12. Haftalık üretim (zamanlanmış görev)

Bkz. `docs/HAFTALIK-GOREV.md`.

## 13. Durum

- **Shorts V2:** hazır (`v2-korea`, `v2-earth-peak`).
- **Uzun video V2:** hazır (`v2-earth-peak`).

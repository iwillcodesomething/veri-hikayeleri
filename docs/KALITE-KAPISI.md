# Kalite kapısı

`python -m hat kalite <proje>` (render öncesi) ve `python -m hat uret <proje>` (render sonrası, teknik kontrollerle). Kapı kalırsa paket "yalnızca inceleme" olarak işaretlenir. Kod: `hat/quality.py`.

1. **Kaynak doğrulama** — her rakam bir iddiaya bağlı ve veriyle yuvarlama toleransı içinde eşleşiyor; veri setleri açık lisanslı; indirme kaydı (SHA-256) var.
2. **Tekrar ve şablon** (YouTube "özgün olmayan içerik" kuralı) — aynı görsel tür art arda en fazla 3 kez; en az 5 farklı görsel tür; diğer videolarla yapı benzerliği < 0.60 (rol+sahne dizisi), metin 6-gram örtüşmesi < 0.03, açılış cümlesi farklı.
3. **Anlatı yayı** — kanca ile açılış (≤45 kelime, ilk ~15 sn), ilk 3 bölümde soru, ≥3 gelişme bölümü, dönüm noktası, sonuç, çekince (uyarı düzeyinde), kapanış; sıra soru → dönüm → sonuç; uzun video 1.100–1.900 kelime; her Short 60–140 kelime ve kanca ile açılış.
4. **Yapay zekâ açıklaması** — senaryodaki `disclosure` bayraklarına göre karar; gerçekçi sentetik insan/ses klonu/değiştirilmiş gerçek olay varsa Studio'da "Evet".
5. **Teknik** — uzun video 8–12 dk, 1920×1080, ses −14 LUFS ±1.5, altyazı süreyi aşmıyor, bölümler YouTube kurallarına uygun (≥3, ilk 0:00, her biri ≥10 sn); Shorts 1080×1920 ve 15–60 sn; küçük resimler 1280×720 ve < 2 MB.

İnsan kontrolü (ben yaptım, her video için yapılmalı): `onizleme-kareler.jpg` her bölümden bir kare; ayrıca rastgele karelerde yazı çakışması, kesilen etiket ve boş sahne kontrolü.

## Format V3 ekleri (`hat/ozgunluk.py`, `format: v3` projelerde)

5. **Format V3 — senaryo ve izlenme süresi** — konu ailesi; `angle.thesis` + `counterpoint`; ≥ 2 "take" (biri ikinci
   yarıda); çekince zorunlu; açık döngü (söz ilk %20'de, cevap son üçte birde); ≥ 6 bölüm, hiçbiri 2,5 dk'dan uzun değil;
   uzun video 9–16 dk; son kart ≥ 8 sn; anlatıcı uzman/kişi gibi konuşmuyor; başlıkta en fazla 1 abartı kelimesi, büyük
   harfle bağırma yok; Short'lar uzun videoya yönlendiriyor (tıklanamayan bağlantı sözü olmadan); para/sağlık konusunda "tavsiye değildir" satırı ve Ekrem'in
   ses girişi (uyarı düzeyinde).
6. **Özgünlük — önceki videolarla** (kayıt: `HAT_OZGUNLUK`, varsayılan `data/ozgunluk-kaydi.json`) — metin 6-gram
   örtüşmesi < 0,03; çekim dizisi < 0,60; açılış cümlesi yeni; başlık benzerliği < 0,70; küçük resim/kapak dHash ≥ 12/64;
   başlık ve küçük resim kalıbı son 2 uzun videodan, kanca türü ve tema bir önceki uzun videodan farklı; aynı projedeki
   Short kapakları birbirinden ≥ 8/64 farklı. Kapı geçerse video kayda eklenir.

Render öncesi yalnız senaryo ve benzerlik: `python -m hat ozgunluk <proje>`.

## Short kuralları (`hat/short_kurallari.py`, V2 ve V3 Short'ları)

7. **Tıklanamayan bağlantıya söz yok** (kesin, durdurur); en çok 65 kelime, son cevaptan sonra en çok %35, kapanış en
   çok 8 kelime, `mechanism` yazılı (deneme, uyarır). Ayrıntı ve gözden geçirme tarihi: FORMAT-V3 §10.
8. **İlk kare dolu** (kesin, durdurur): `hook_line` yazılı (1–2 satır, rakamsız, soru) ve render edilen videonun ilk
   karesinde parlak alan ≥ %3. Sorunun cevabı metnin yarısından önce verilmez (deneme, uyarır). FORMAT-V3 §11.

# Kalite kapısı

`python -m hat kalite <proje>` (render öncesi) ve `python -m hat uret <proje>` (render sonrası, teknik kontrollerle). Kapı kalırsa paket "yalnızca inceleme" olarak işaretlenir. Kod: `hat/quality.py`.

1. **Kaynak doğrulama** — her rakam bir iddiaya bağlı ve veriyle yuvarlama toleransı içinde eşleşiyor; veri setleri açık lisanslı; indirme kaydı (SHA-256) var.
2. **Tekrar ve şablon** (YouTube "özgün olmayan içerik" kuralı) — aynı görsel tür art arda en fazla 3 kez; en az 5 farklı görsel tür; diğer videolarla yapı benzerliği < 0.60 (rol+sahne dizisi), metin 6-gram örtüşmesi < 0.03, açılış cümlesi farklı.
3. **Anlatı yayı** — kanca ile açılış (≤45 kelime, ilk ~15 sn), ilk 3 bölümde soru, ≥3 gelişme bölümü, dönüm noktası, sonuç, çekince (uyarı düzeyinde), kapanış; sıra soru → dönüm → sonuç; uzun video 1.100–1.900 kelime; her Short 60–140 kelime ve kanca ile açılış.
4. **Yapay zekâ açıklaması** — senaryodaki `disclosure` bayraklarına göre karar; gerçekçi sentetik insan/ses klonu/değiştirilmiş gerçek olay varsa Studio'da "Evet".
5. **Teknik** — uzun video 8–12 dk, 1920×1080, ses −14 LUFS ±1.5, altyazı süreyi aşmıyor, bölümler YouTube kurallarına uygun (≥3, ilk 0:00, her biri ≥10 sn); Shorts 1080×1920 ve 15–60 sn; küçük resimler 1280×720 ve < 2 MB.

İnsan kontrolü (ben yaptım, her video için yapılmalı): `onizleme-kareler.jpg` her bölümden bir kare; ayrıca rastgele karelerde yazı çakışması, kesilen etiket ve boş sahne kontrolü.

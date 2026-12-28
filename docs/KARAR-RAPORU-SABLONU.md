# 4 haftalık karar raporu — şablon (V18)

`python -m hat karar-raporu --rapor <raporlar klasörü>` bu şablonu doldurur (`karar-raporu.md` + `.json`). Elle
yazılmaz; sayı eksikse "veri yok" kalır. Sohbette Ekrem'e giden özet yalnız **Kararlar** tablosudur.

## Kararlar

| Konu | Karar | Gerekçe |
|---|---|---|
| Kanal | HIZLANDIR / SÜRDÜR / DEĞİŞTİR / VERİ YETERSİZ | abone artışı, eşikler |
| YPP (para kazanma) | UZUN VİDEOYA AĞIRLIK VER / SÜRDÜR / VERİ YETERSİZ | haftalık saat hızı, eşiğe kalan (tahmin) |
| Short formatı (V14) | SÜRDÜR / SÜRDÜR VE İYİLEŞTİR / GERİ DÖN / DEĞİŞTİR / BEKLE / VERİ YETERSİZ | eski–yeni fark |
| Uzun video (V15) | SÜRDÜR / AÇILIŞI / 90. SANİYEYİ / ORTAYI DÜZELT / VERİ YETERSİZ | ortalama izlenme, eğri |
| Konu seçimi / vay be (V17) | PUAN İŞE YARIYOR (eşik) / TAHMİN ETMİYOR / ZAYIF İLİŞKİ / VERİ YETERSİZ | sıra korelasyonu |
| Diller (V16) | SÜRDÜR / DİLLERİ DARALT / VERİ YETERSİZ | dil payları, dublaj maliyeti |

## Kanal
- Abone (başlangıç 1, 20.12.2026); son 28 günde net
- Toplam izlenme; video sayısı
- Son 7 gün izlenme ve önceki 7 güne göre değişim

## YPP (para kazanma eşiği)
- Uzun video izlenme saati / 8.000 (1 Şubat 2027'den itibaren yeni başvuru eşiği; `hat/ypp.py`)
- Abone / 1.000
- Haftalık hız ve eşiğe kalan hafta (doğrusal tahmin)

## Ayrıntılar
short-deney.md, uzun-tutma.md, dil-getirisi.md, vay-kalibre.md — aynı klasörde, her biri kendi karar kuralıyla.

## Sonraki adım (rapordan sonra, sohbette)
Her "DEĞİŞTİR / DÜZELT / DARALT" kararı için sohbetteki oturum Ekrem'e tek bir öneri ve onay sorusu getirir; kod ya da
kanal değişikliği onaydan sonra yapılır.

# Ölçüm ve karar kuralları (V14–V18)

Bütün araçlar haftalık "Izlenme raporu"nun `raporlar` dalına yazdığı `<tarih>.json` dosyasını okur; ek API isteği
yoktur (`--canli` aynı veriyi o an çeker, yalnız okuma). **Veri yetersizse karar "VERİ YETERSİZ"dir** ve gerekçe
neyin eksik olduğunu yazar; hiçbir araç eksik veriyi tahminle doldurmaz. Eşikler kodda ve
`data/deney/short-tutma.yaml`'dadır; değiştirmek bir karar olarak KARARLAR.md'ye yazılır.

## V14 — Short tutma deneyi (`python -m hat short-deney`)

- **Ölçüt:** Analytics `averageViewPercentage` (döngüyle %100'ü geçebilir). Hedef ≥ %50.
- **Gruplar:** yeni = 23 Aralık 2026 ve sonrasında yayımlanan Short'lar (22 Aralık üretimi: ilk 2 sn'de tek rakam,
  "vay be" filtresi); eski = öncekiler. Elle gruplama `gruplar:` ile.
- **Sayılanlar:** rapor bitişinden en az 3 gün önce yayımlanmış, herkese açık, en az 30 izlenmeli Short'lar.
- **Karar (ilk tutan):**
  1. Yeni grupta < 5 Short → VERİ YETERSİZ.
  2. Yeni ortalama ≥ %50 → SÜRDÜR.
  3. Eski grupta ≥ 5 Short ve fark > 2 standart hata: yeni iyi → SÜRDÜR VE İYİLEŞTİR; yeni kötü → GERİ DÖN.
  4. Yeni grupta ≥ 15 Short, hedefin altında, fark belirsiz → DEĞİŞTİR (yeni kanca/süre denemesi).
  5. Aksi hâlde → BEKLE.
- **Bilinen:** 22 Aralık sabahı eski formatın iki Short'u %32 ve %28 ölçüldü (sohbetteki rapordan). Bu sayılar
  araçta sabit değildir; karar her hafta rapordan yeniden hesaplanır.

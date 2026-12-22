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

## V15 — Uzun video tutma (`python -m hat uzun-tutma`)

- **Format kuralları (altyazının gerçek zamanlamasıyla):** başlıktaki ilk rakam ilk 30 sn'de söylenir (başlıkta rakam
  yoksa herhangi bir rakam); 75–105 sn arasında soru ya da ilerisini vaat eden bir cümle ("But here's …", "the twist",
  "wait" …). Kalite kapısında uyarı; `--kontrol <paket>` 1 döner.
- **Ölçüt:** ortalama izlenme ≥ %25; 30. ve 90. saniyede kalan izleyici V1 eğrisinden (`tutma.json`).
- **Sayılanlar:** en az 7 günlük, herkese açık, en az 50 izlenmeli uzun videolar; karar için en az 2.
- **Karar:** < 2 video → VERİ YETERSİZ; ortalama ≥ %25 → SÜRDÜR; değilse eğriye göre: 30. sn'de kalan < %50 →
  AÇILIŞI DÜZELT; 90. sn'de kalan / 30. sn'de kalan < 0,6 → 90. SANİYEYİ DÜZELT; aksi hâlde ORTAYI DÜZELT. Eğri
  yoksa HEDEFİN ALTINDA (nerede kaybedildiği bilinmiyor).
- **Sınır:** rakam yazıyla söylenirse ("forty-five") eşleşmez; senaryolar rakamı rakamla yazar.

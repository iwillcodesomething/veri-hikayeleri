# Ölçüm ve karar kuralları (V14–V18)

Bütün araçlar haftalık "Izlenme raporu"nun `raporlar` dalına yazdığı `<tarih>.json` dosyasını okur; ek API isteği
yoktur (`--canli` aynı veriyi o an çeker, yalnız okuma). **Veri yetersizse karar "VERİ YETERSİZ"dir** ve gerekçe
neyin eksik olduğunu yazar; hiçbir araç eksik veriyi tahminle doldurmaz. Eşikler kodda ve
`data/deney/short-tutma.yaml`'dadır; değiştirmek bir karar olarak KARARLAR.md'ye yazılır.

## V14 — Short tutma deneyi (`python -m hat short-deney`)

- **Ölçüt:** Analytics `averageViewPercentage`, Short başına en çok %100 sayılır (27.12.2026: 26 kalan izleyicili tek
  Short %887 gösterip grup ortalamasını %182'ye çıkarmıştı). Hedef ≥ %50. Kaydıranları içermez; açılış için kalma
  oranına bakılır (docs/OLCUM-VE-KONU-SECIMI.md).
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

## V16 — Dil getirisi ve dublaj verimliliği (`python -m hat dil-getirisi`)

- **Getiri (vekil):** Analytics altyazı/ses dili kırılımı vermediği için ülke kırılımı. Her dil için dilin açık
  çoğunluk olduğu ülkeler (`LANG_COUNTRIES`); pay = o dilde yerel başlığı olan videolarda bu ülkelerden gelen izlenme /
  aynı videoların toplam izlenmesi. Altyazının açıldığını göstermez.
- **Maliyet:** `dublaj-cikti/*` dallarındaki dublaj raporları: parça sayısı, ilk denemede sığmayan parça, yeniden
  deneme, kısaltma istenen bölüm, en yüksek hızlandırma, konuşma tanıma hata oranı (ölçüldüyse).
- **Karar (dil başına):** dönemde toplam izlenme < 1.000 → VERİ YETERSİZ; pay ≥ %3 → TUT, DUBLAJ ÖNCELİKLİ;
  %1–3 → TUT (altyazı yeter); < %1 ve dilin en eski videosu ≥ 28 günlük → DUBLAJI BIRAK; aksi hâlde İZLE.
- **Sınır:** dublaj ses kanalı kanalda henüz açık değil; dublajın kendi getirisi ölçülemez.
- **İlk maliyet tablosu (22.12.2026, 162 parça raporu):** en pahalı diller Hintçe (18 parçanın 12'si ilk denemede
  sığmadı, 91 bölüm kısaltma istedi) ve Arapça (21'in 15'i, 75 bölüm); en ucuzu Fransızca (12'nin hiçbiri sığmazlık
  vermedi, 9 bölüm). Getiri verisi gelince düşük paylı ve pahalı diller ilk bırakılacak adaylardır.

## V17 — "Vay be" puanı kalibrasyonu (`python -m hat vay-kalibre`)

- **Puan (0–5) = karşılanan ölçüt sayısı.** Üretim konuyu seçerken, izlenme verisinden önce `data/vay-puanlari.yaml`'a
  yazar; sonradan değiştirilmez, geriye dönük puan yazılmaz (yoksa kalibrasyon kendini doğrular).

  | Ölçüt | Karşılanır, eğer |
  |---|---|
  | `rakam` | Tek bir rakam, ilk 2 saniyede söylenip ekrana sığıyor |
  | `ters` | Çoğu izleyici yönünü yanlış tahmin eder (sezgiye ters) |
  | `buyukluk` | En az 2 kat fark, ya da ilk / rekor / tek |
  | `yakinlik` | İzleyicinin tanıdığı bir ülke, kişi ya da günlük şeyle karşılaştırma |
  | `kaynak` | Tek resmi kaynak; ekranda çekince gerektirmiyor |

- **Ölçüt:** günlük izlenme = izlenme / min(yaş, 28) gün; ayrıca ortalama izlenme yüzdesi. Short ve uzun ayrı.
- **Karar (en az 8 puanlı, 3+ günlük, herkese açık video):** < 8 → VERİ YETERSİZ; Spearman(puan, günlük izlenme) ≥ 0,3
  → PUAN İŞE YARIYOR ve eşik önerisi (puanı ≥ s olanların ortancası altındakilerin ≥ 1,5 katı olan en küçük s; her
  iki tarafta en az 3 video; yoksa eşik 4 kalır); ≤ 0,1 → PUAN TAHMİN ETMİYOR (ölçüt tablosu hangisinin işe
  yaramadığını gösterir); arası → ZAYIF İLİŞKİ.
- **Durum (22.12.2026):** kayıt boş. 22 Aralık üretimindeki puanlar repoda yazılı değil; ilk kayıtlı puanlar cuma
  üretiminden gelecek. Haftada ~8 Short ile karar en erken 2 hafta sonra.

## V18 — 4 haftalık karar raporu (`python -m hat karar-raporu`)

- **Ne zaman:** ≈ 19 Ocak 2027 (kanal 20 Aralık'ta yayına girdi). Haftalık rapor iş akışı her pazartesi de yazar;
  19 Ocak'takini Ekrem'e sohbetteki oturum getirir.
- **Girdi:** `raporlar` dalındaki en yeni `<tarih>.json` (+ bir önceki, eğilim için), `tutma.json`, `dil-verisi.json`,
  `data/vay-puanlari.yaml`. Eksik bölüm "veri yok", kararı VERİ YETERSİZ.
- **Kurallar:**
  - Kanal: 20.12.2026'daki 1 aboneden bu yana net ≥ 100 → HIZLANDIR; 20–99 → SÜRDÜR; < 20 → DEĞİŞTİR. (Ekrem'e
    verilen tahmin 4 haftada 20–100 aboneydi; kural bu aralığa göre kuruldu.)
  - YPP: son iki raporun uzun video saati farkından haftalık hız; eşiğe kalan > 52 hafta (tahmin) ya da hız yok →
    UZUN VİDEOYA AĞIRLIK VER; ≤ 52 → SÜRDÜR; tek rapor → VERİ YETERSİZ.
  - Short formatı, uzun video, konu seçimi, diller: V14, V15, V17, V16 kararları aynen; dillerde "dublajı bırak"
    çıkan dil varsa DİLLERİ DARALT.
- **Şablon:** `docs/KARAR-RAPORU-SABLONU.md`.

## V20 — YPP izlenme saati planı (`python -m hat saat-plani [--trafik]`)

- **Şimdiki hız:** rapor dönemindeki uzun video izlenme dakikaları / 60 / hafta (Shorts sayılmaz). İki rapor varsa
  YPP toplamı farkı da yazılır.
- **Gereken hız:** (8.000 − mevcut saat) / 52 hafta (1 Şubat 2027 eşiği, `hat/ypp.py`; önceden 4.000).
- **Kaldıraçlar:** haftalık saat ≈ haftalık uzun video × video başına izlenme × ortalama izleme süresi. Gereken çarpan
  önce V15 tutma hedefinin (%25) getireceği paya, kalanı izlenme/video ya da haftalık uzun video sayısına bölünür.
- **Durum:** izlenen uzun video yoksa VERİ YETERSİZ; çarpan ≤ 1 → YOLDA; > 1 → HIZLANMALI.
- **Trafik kaynağı (`--trafik`):** uzun videolara gelen izlenmenin kaynak payı; Shorts payı %10'un altındaysa
  "Full story" bağlantıları ve Studio'daki "İlgili video" alanı izleyici taşımıyor demektir.

# Veri Hikâyeleri — yapay zekâ yönetimli YouTube kanalı

Açık verilerden, harici API kullanmadan, kodla üretilen animasyonlu İngilizce veri hikâyeleri. Haftada 1 uzun video (8–12 dk) + o videodan 3 Shorts. Konular: ekonomi, nüfus, enerji, coğrafya, bilim. Siyaset ve finansal tavsiye yok.

Yapay zekâ videoyu, başlığı, açıklamayı, altyazıyı ve küçük resimleri **yayına hazır paket** olarak hazırlar; yüklemeyi ve yayın onayını kanal sahibi YouTube Studio'dan yapar.

## Durum

| | |
|---|---|
| Üretim hattı | V0 hazır (bu depo) |
| Pilot 1 | *Solar Just Passed Wind. Nuclear Is Next.* — uzun video + 3 Shorts |
| Pilot 2 | *The Year Humanity Became Urban* — uzun video + 3 Shorts |
| Paketler | `paketler` dalında (tam 1080p paketler) + Google Drive'da "YouTube pilotlar v0" klasörü (Shorts, 720p önizlemeler, metinler) |
| Kanal adı | Öneriler: `docs/KANAL-KIMLIGI.md` (önerim: **Plot Twist Data**) |
| Sonraki 10 konu | `docs/KONULAR.md` |

## Hat nasıl çalışır

```
açık veri (GitHub'daki resmi kopyalar)
  └─ python -m hat veri        → data/manifest.json (SHA-256, tarih, lisans) + data/extracts/*.csv
senaryo (projects/<id>/script.yaml): anlatım + sahneler + her rakamın iddiası
  └─ python -m hat dogrula     → her rakam veriden yeniden hesaplanır; tutmazsa üretim durur
  └─ python -m hat kalite      → kaynak, tekrar/şablon, anlatı yayı, yapay zekâ bildirimi
  └─ python -m hat uret        → Kokoro ses (yerel) → matplotlib sahneleri → ffmpeg montaj
                                 → SRT altyazı → 3 küçük resim → yayın paketi (.zip)
```

Her şey yerelde çalışır: TTS modeli (Kokoro-82M, Apache-2.0) işlemcide, animasyon matplotlib ile, montaj ffmpeg ile. Hiçbir ücretli veya harici API yok.

## Kurulum

```
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
sudo apt install ffmpeg fonts-inter    # Inter fontu yoksa DejaVu'ya düşer
python -m hat model                    # Kokoro model dosyaları (~350 MB) → models/
python -m hat veri                     # veriyi indir, kesitleri üret
python -m pytest -q                    # testler
python -m hat uret p01-solar           # ~7 dk (4 çekirdek)
python -m hat kimlik                   # kanal adı logo/kapak önerileri → build/kimlik/
```

Çıktı: `build/<id>/paket-<id>.zip` → içinde `YUKLEME.md` adım adım yükleme rehberi.

## Belgeler

- `KARARLAR.md` — her teknik kararın gerekçesi (veri kaynakları, ses lisansı, neden matplotlib, vb.)
- `YOL-HARITASI.md` — onaylı yol haritasının uygulama durumu
- `docs/SENARYO-REHBERI.md` — yeni video senaryosu nasıl yazılır
- `docs/KALITE-KAPISI.md` — kalite kapısının kontrolleri
- `docs/KONULAR.md` — ilk 12 konu
- `docs/KANAL-KIMLIGI.md` — kanal adı, logo, kapak önerileri

## Lisanslar

Kod: özel depo. Veriler: Our World in Data / Ember (CC BY 4.0), Dünya Bankası WDI via Gapminder (CC BY 4.0) — her videonun açıklamasında kaynak gösterilir. Ses modeli: Kokoro-82M (Apache-2.0), kokoro-onnx (MIT). Font: Inter (SIL OFL).

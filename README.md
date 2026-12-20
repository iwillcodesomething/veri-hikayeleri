# Veri Hikâyeleri — yapay zekâ yönetimli YouTube kanalı

Açık verilerden, harici API kullanmadan, kodla üretilen animasyonlu İngilizce veri hikâyeleri. Haftada 1 uzun video (8–12 dk) + o videodan 3 Shorts. Konular: ekonomi, nüfus, enerji, coğrafya, bilim. Siyaset ve finansal tavsiye yok.

Yapay zekâ videoyu, başlığı, açıklamayı, altyazıyı ve küçük resimleri **yayına hazır paket** olarak hazırlar. Yayın aracı kurulduktan sonra (`docs/YAYIN-KURULUM.md`) kanal sahibinin "yayınla" onayıyla yüklemeyi ve zamanlamayı GitHub Actions yapar; izlenme raporu her hafta `raporlar` dalına yazılır.

## Durum

| | |
|---|---|
| Üretim hattı | V0 hazır (bu depo) |
| Pilot 1 | *Solar Just Passed Wind. Nuclear Is Next.* — uzun video + 3 Shorts |
| Pilot 2 | *The Year Humanity Became Urban* — uzun video + 3 Shorts |
| Paketler | `paketler` dalında (tam 1080p paketler) + Google Drive'da "YouTube pilotlar v0" klasörü (Shorts, 720p önizlemeler, metinler) |
| Kanal adı | **Curvelore** (`data/channel.yaml`, `docs/KANAL-KIMLIGI.md`) |
| Format V2 | **Shorts hazır**: sert kesmeler, kelime kelime altyazı, dönen dünya / insan ızgarası / sayaçlar, kodla üretilen müzik (CC0). Kurallar: `docs/FORMAT-V2.md`. Deneme: `projects/v2-korea` |
| Yayın aracı | Yükleme, zamanlama, küçük resim, altyazı ve haftalık izlenme raporu (`hat/yayin/`); kurulum `docs/YAYIN-KURULUM.md` |
| Format V3 | **Para kazanma odaklı**: uzun video ağırlığı, özgünlük kaydı ve benzerlik kapısı, isteğe bağlı ses girişi. Kurallar: `docs/FORMAT-V3.md` |
| Sonraki 12 konu | `docs/KONULAR.md` (V3: sağlık, para, iş, teknoloji önde); eski listeler `docs/KONULAR-V2.md`, `docs/KONULAR-V1.md` |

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

## Format V2 (Shorts)

```
python -m hat uret v2-korea --taslak   # 540×960 önizleme, ~1 dk
python -m hat uret v2-korea            # 1080×1920 + kapak + kalite kapısı + yükleme metni, ~2-3 dk
```

Senaryoda `format: v2` olan projeler `hat/v2/` motoruyla üretilir. Uzun videolar şimdilik V1 hattıyla üretilir.

## Yayın ve ölçüm (`hat/yayin/`, yalnız standart kütüphane)

```
python -m hat yayinla <paket-klasörü> --zaman 2026-12-23T02:00   # deneme: denetim + takvim, hiçbir şey gönderilmez
python -m hat yayinla <paket-klasörü> --zaman … --gercek          # gerçek yükleme (YT_* ortam değişkenleri gerekir)
python -m hat paket-gonder <paket-klasörü>                        # 95 MB parçalarla paket/<ad> dalına
python -m hat rapor --gun 28                                      # salt okunur izlenme raporu
python -m hat radar                                               # V3: konu radarı (yayın takvimi + veri deposu değişikliği)
python -m hat varyant <id>                                        # V2: 3 başlık + 3 küçük resim (Test & Compare)
python -m hat ceviri <id> --dizin <paket>                         # V5: çeviri rakam kapısı, es/pt altyazı + yerel başlık/açıklama
python -m hat topluluk <id>                                       # V6: topluluk gönderisi, anket, sabit yorum taslakları
python -m hat yorumlar                                            # V6: yorumlar (salt okunur) + cevap taslakları
python -m hat kes <id> --dizin <paket> --zaman <TR>              # V9: uzun videodan 5–6 Short + haftalık plan
python -m hat tazele                                              # V8: yayımlanmış videoların rakamları güncel veriyle (önce: hat veri --zorla)
python -m hat tazele-uygula [--gercek]                            # V8: güncelleme satırını açıklamaya ekle (varsayılan deneme)
python -m hat duzen [--gercek]                                    # V4: oynatma listeleri, Short→uzun bağlantıları, sabit yorum (varsayılan deneme)
python -m hat panel --rapor build/raporlar                       # V10: tek sayfalık kanal paneli (panel.html)
python -m hat tutma --gun 28                                      # V1: izlenme eğrisi, düşüş noktaları, senaryo kuralları
```

İş akışları: `.github/workflows/yayinla.yml` (elle, varsayılan deneme), `.github/workflows/rapor.yml` (pazartesi 08:00 TR).

## Belgeler

- `docs/YOL-HARITASI-V10.md` — V1–V10 geliştirme yol haritası (sürüm başına kabul ölçütü)
- `docs/YAYIN-KURULUM.md` — tek seferlik Google/GitHub kurulumu ve doğrulanan Google kuralları
- `docs/OLCUM-VE-KONU-SECIMI.md` — izlenme sayılarının konu, başlık ve kanca kararlarına etkisi

- `docs/FORMAT-V2.md` — kanca, tempo, görsel dil, ses/müzik lisansı, başlık kuralları
- `docs/FORMAT-V3.md` — para kazanma: YPP kuralları (kaynaklı), uzun video, özgünlük kapısı, ses yuvası
- `.claude/skills/curvelore-metin/SKILL.md` — gizli mizah-duygu deposundaki becerilerin (çalışma anında `python -m hat beceriler`) başlık, kanca, Short ve "Our read" metinlerine uyarlaması (`python -m hat viral <id>`)

- `KARARLAR.md` — her teknik kararın gerekçesi (veri kaynakları, ses lisansı, neden matplotlib, vb.)
- `YOL-HARITASI.md` — onaylı yol haritasının uygulama durumu
- `docs/SENARYO-REHBERI.md` — yeni video senaryosu nasıl yazılır
- `docs/KALITE-KAPISI.md` — kalite kapısının kontrolleri
- `docs/KONULAR.md` — sıradaki 12 konu (V3)
- `docs/KANAL-KIMLIGI.md` — kanal adı, logo, kapak önerileri

## Lisanslar

Kod: özel depo. Veriler: Our World in Data / Ember (CC BY 4.0), Dünya Bankası WDI via Gapminder (CC BY 4.0) — her videonun açıklamasında kaynak gösterilir. Ses modeli: Kokoro-82M (Apache-2.0), kokoro-onnx (MIT). Font: Inter (SIL OFL). Harita sınırları: Natural Earth (kamu malı). V2 müzik ve efektleri: bu depodaki kodla üretilir, CC0 1.0. V2 nüfus verisi: UN WPP 2024 via Gapminder (CC BY 4.0).

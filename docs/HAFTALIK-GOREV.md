# Haftalık video üretimi (salı 18:47, İstanbul)

Haftalık görev **Format V2** ile 1 uzun video + 3 Short üretir. Dal: `format-v2` (PR #2 birleşene kadar; sonra `kurulum/hafta-0` ya da `main`).

## Adımlar

```
git clone https://github.com/iwillcodesomething/veri-hikayeleri && cd veri-hikayeleri
git checkout format-v2
python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
python -m hat model                 # Kokoro ses modeli (~350 MB)
python -m hat veri                  # açık veriyi indir; kesitler depoda olduğu için yalnız yeni veri seti eklenince gerekir

# 0. İzlenme raporunu oku (kurulum bittiyse): raporlar dalında son.md; kurallar docs/OLCUM-VE-KONU-SECIMI.md
# 1. docs/KONULAR.md'den sıradaki konuyu seç (rapor bir konu ailesini öne çıkarıyorsa ona öncelik ver) (yapılanlar: v2-korea (deneme), v2-earth-peak)
# 2. projects/<yeni-id>/script.yaml yaz: format: v2, long (bölümlü, ~1.300+ kelime, 8+ dk) + shorts (3 adet)
#    Şablon: projects/v2-earth-peak/script.yaml. Kurallar: docs/FORMAT-V2.md
python -m hat dogrula <yeni-id>      # her rakam veriyle eşleşmeli; eşleşmezse senaryoyu düzelt
python -m hat uret <yeni-id> --taslak   # hızlı önizleme (isteğe bağlı)
python -m hat uret <yeni-id>         # son çıktı + kalite kapısı (çıkış kodu 0 = geçti, 2 = kaldı)
```

Süre: uzun video ~15–25 dk render (4 çekirdek), her Short ~2 dk.

## Çıktılar (`build/<id>/`)

- `render/<id>.mp4` (uzun video, 1920×1080), `render/short-*.mp4` (1080×1920)
- `kucuk-resim.png` (1280×720), `short-*-kapak.png`
- `uzun-video.srt`, `short-*.srt`
- `uzun-video-yukleme-metni.txt`, `short-*-yukleme-metni.txt` (başlık, açıklama, bölümler, kaynaklar, etiketler)
- `kalite-kapisi.md`, `onizleme-kareler.jpg`

## Teslim

Dosyaları `/mnt/project-files/youtube/<YYYY-MM-DD>-<konu>/` altına kopyala, ~10 sn sonra var olduklarını kontrol et; kanala dosyaları ek olarak, başlık/açıklama/etiketleri kopyalanabilir kod bloklarında ver.

Yayın aracı kuruluysa (`docs/YAYIN-KURULUM.md`) ayrıca:

```
python -m hat yayinla /mnt/project-files/youtube/<YYYY-MM-DD>-<konu> --zaman <ilk yayın, TR saati>   # deneme
python -m hat paket-gonder /mnt/project-files/youtube/<YYYY-MM-DD>-<konu>                           # paket/<ad> dalı
```

ve yayın takvimini Ekrem'e sor. Yükleme yalnız onun "yayınla" onayından sonra, sohbetteki oturum tarafından başlatılır
(`.claude/skills/kanal-yonetimi/SKILL.md`). Zamanlanmış görev kendisi yükleme başlatmaz; hesap girişi ve para harcama yok.

## Kalite kapısı kalırsa

Yayına önerme. `kalite-kapisi.md`'deki ❌ satırını düzelt (çoğu zaman: uzun cümleyi böl, süre 8 dk'nın altındaysa bölüm ekle, rakam kaynaksızsa iddia ekle) ve yeniden üret.

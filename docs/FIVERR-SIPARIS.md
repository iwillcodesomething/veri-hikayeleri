# Fiverr siparişi: veriden teslim edilecek videoya

Fiverr hesabı, mesajlaşma, teslim düğmesi ve para çekme Ekrem'de. Senaryo, üretim ve teslim dosyaları Claude'da.
Bu depo **herkese açık**: müşteri verisi, senaryosu ve videosu depoya asla girmez (`.gitignore`: `projects/musteri-*/`,
`data/extracts/musteri-*`, `data/sources.local.yaml`, `data/manifest.local.json`). Kalıcı kopyalar proje klasöründe:
`/mnt/project-files/fiverr/siparisler/<kod>/`.

## 1. Sipariş gelince (Ekrem, ~5 dk)

Kanala yazın: sipariş kodu (Fiverr'deki #FO… numarası), paket, teslim tarihi. Müşterinin yüklediği dosyaları ve
Requirements cevaplarını aynı mesaja ekleyin/kopyalayın. Başka bir şey gerekmez.

## 2. Üretim (Claude, sipariş başına tahmini 1–3 saat)

```
kod=fo123                                         # Fiverr sipariş numarasından, yalnız harf/rakam
mkdir -p /mnt/project-files/fiverr/siparisler/$kod/{girdi,teslim}
# müşteri dosyaları → girdi/

python tools/musteri_verisi.py /mnt/project-files/fiverr/siparisler/$kod/girdi/veri.xlsx $kod \
    --kaynak "Acme Corp, 2025 annual report" --varlik-sutunu Region --yil-sutunu Year
# → veri seti adı: musteri-fo123 (depoya girmez)
```

Senaryo: `projects/musteri-$kod/script.yaml`. En yakın portföy örneğini kopyalayıp başla:

| Paket | Başlangıç örneği | Not |
|---|---|---|
| Basic (dikey 30–60 sn) | `projects/pf-a-yasam` | `shorts:` bölümü |
| Standard (yatay 2–3 dk) | `projects/pf-c-rapor` | `long:` bölümü, `burn_captions: true` isteğe bağlı |
| Premium (5–8 dk + 2 Short) | `projects/pf-c-rapor` + `pf-a-yasam` | `long:` + iki `shorts:` |

Her sipariş senaryosunda: `portfolio: true` (kanalın 8–12 dk ve bölüm kuralları yerine portföy kuralları; ≤ 75 sn
sınırı yalnız `gig_video: true` olan ilan videosunda), `datasets: [musteri-<kod>]`, kapanışta
`{type: endcard, name: "<müşteri markası>", tagline: "…", button: "…"}`, müşterinin renkleri için
`look: {base: grafit, bg_top: "#…", bg_bottom: "#…", red: "#…"}` (vurgu rengi `red` anahtarındadır).
Logo gerekiyorsa son kareye ffmpeg overlay ile eklenir.

```
python -m hat uret musteri-$kod --taslak          # yarım çözünürlük, hızlı önizleme
python -m hat uret musteri-$kod                   # tam üretim + kalite kapısı (kalite-kapisi.md)
cp build/musteri-$kod/render/*.mp4 build/musteri-$kod/*.srt build/musteri-$kod/*kapak*.png \
   /mnt/project-files/fiverr/siparisler/$kod/teslim/
cp projects/musteri-$kod/script.yaml /mnt/project-files/fiverr/siparisler/$kod/   # senaryo yedeği
```

Kalite kapısı geçmeden teslim yok. Müşteri verisinde tutarsızlık varsa üretimden önce Ekrem'e tek satırla sorulur
(mesaj taslağı 2).

Gerekirse üretim öncesi müşteriye kısa bir taslak (hikâye ve ana rakamlar) gönderilir; teslim süresi 3 günse bu
adım atlanır.

## 3. Teslim (Ekrem, ~5–10 dk)

Claude kanala teslim dosyalarını ve doldurulmuş teslim mesajını (taslak 4) koyar. Ekrem Fiverr'de
**Deliver now** → dosyaları yükle → mesajı yapıştır → gönder.

## 4. Revizyon

Müşterinin notunu kanala yapıştırın. Claude senaryoyu düzeltir, yeniden üretir, yeni dosyaları ve revizyon mesajını
(taslak 5) kanala koyar.

## Kurallar

- Müşterinin videosu ya da verisi, müşteri açıkça izin vermeden portföyde veya kanalda kullanılmaz (Fiverr kuralı).
- Gerçek bir kişinin sesi veya yüzü taklit edilmez; siyasi kampanya ve yanıltıcı grafik yapılmaz.
- Müşteri "yapay zekâ kullanmayın" derse sipariş başında söylenir; ses için kendi kaydını isteyebilir
  (`visual.audio_file`, bkz. FORMAT-V3 ses yuvası).

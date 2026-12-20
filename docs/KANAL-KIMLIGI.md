# Kanal kimliği

**Güncel ad: Curvelore** (2026-12-20). Kanal önce "Plot Twist Data" adıyla açıldı; aynı adlı başka kanallar olduğu için Ekrem adı Curvelore yaptı. Görsel dil (koyu lacivert zemin, kesişen sarı-mavi çizgi işareti, Inter yazı) aynı kaldı.

- Slogan: *The stories behind the curves*
- Kanal açıklaması ve ad: `data/channel.yaml` (bitiş ekranı ve video açıklamaları buradan okur)
- Kapak 2560×1440 ve profil 800×800: `python -m hat kimlik` ya da `hat.brand.export_for_youtube`
- Tanıtıcı şimdilik @plottwistdata-h3w; YouTube izin verdiğinde değiştirilecek.

## İlk öneriler (2026-12-19)


Logo (800×800) ve kapak (2560×1440, ortadaki 1546×423 alan her cihazda görünür) görselleri kodla üretildi: `python -m hat kimlik` → `build/kimlik/`. `paketler` dalında ve Drive'da `kanal-kimligi.zip` olarak teslim edildi.

| # | Ad | Slogan | Logo fikri | Artı | Eksi |
|---|---|---|---|---|---|
| 1 | **Plot Twist Data** (önerim) | The surprising stories inside open data | Kesişen iki çizgi (yükselen sarı, düşen mavi) | Anlatı tarzımızı anlatıyor: her videoda verideki bir "ters köşe" var (Pakistan, kırsal bilmecesi). Akılda kalıcı. | "Plot Twist" kelimesi YouTube'da yaygın; tutarlılık için "Data" eki şart |
| 2 | The Long Curve | How the world changes, one chart at a time | S biçimli büyüme eğrisi | Sakin, güvenilir, uzun vadeli eğilim vurgusu | Daha az merak uyandırıcı |
| 3 | Hundred Dots | The world, explained out of 100 | 10×10 nokta ızgarası (58'i dolu) | Görsel imza: her videoda "100 nokta" sahnesi | Konu çeşitlendikçe dar kalabilir |

**Seçimim: Plot Twist Data.** Gerekçe: kanalın özgünlüğü her videodaki "verideki sürpriz" anından geliyor; ad bunu vaat ediyor ve İngilizce konuşan izleyiciye ilk bakışta ne izleyeceğini söylüyor.

Kontrol edilmeyenler: YouTube'da bu adların ve @kullanıcı adlarının boş olup olmadığını bu oturumdan doğrulayamadım. Basit bir web aramasında üç ad için birebir aynı isimli bir veri kanalı çıkmadı; "Plot Twist" adını kullanan genel kanallar var. Kanalı açarken Studio'da @plottwistdata gibi bir tanıtıcının boş olup olmadığını görürsünüz.

Ad seçildiğinde yapılacaklar: `projects/*/script.yaml` içine `channel_name` eklenir, bitiş ekranı ve küçük resimler yeniden üretilir (otomatik, ~10 dk).

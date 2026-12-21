# V11: Çok dilli dublaj

Amaç: her uzun video ve Short tek videoda 11 dilde (İngilizce + 10) izlenebilsin. Ayrı kanal ya da aynı videonun ayrı
dilde yeniden yüklenmesi yok: YouTube'un "çok dilli ses" özelliğiyle izleyici kendi dilinin ses kanalını seçer (ya da
YouTube dil tercihine göre otomatik çalar). Görüntü, izlenme, yorum ve beğeniler tek videoda toplanır; kopya içerik
("reused content") riski doğmaz.

## Diller ve gerekçe

| Kod | Dil | Neden |
|---|---|---|
| es | İspanyolca | Meksika, İspanya, Latin Amerika, ABD'deki İspanyolca konuşanlar: en büyük ikinci YouTube dili |
| pt | Portekizce (Brezilya) | Brezilya YouTube'un en büyük birkaç pazarından biri |
| hi | Hintçe | Hindistan YouTube'un en büyük izleyici ülkesi |
| ar | Arapça | Suudi Arabistan, Mısır, Körfez: çok izleyen, yüksek reklam gelirli bölge |
| id | Endonezce | Endonezya en büyük birkaç pazardan biri |
| fr | Fransızca | Fransa, Kanada, Batı ve Kuzey Afrika |
| de | Almanca | Almanya, Avusturya, İsviçre: yüksek reklam geliri (RPM) |
| ja | Japonca | Japonya: büyük ve yüksek RPM'li pazar |
| ru | Rusça | Rusya'da YouTube yavaşlatılmış olsa da Kazakistan, Ukrayna, Baltık, dünyadaki Rusça konuşanlar |
| tr | Türkçe | Türkiye büyük bir YouTube pazarı; kanal sahibinin dili |

Liste `hat/diller.py` ve `hat/dublaj.py` (VOICES) içindedir. Dil eklemek: senaryoya `translations/<dil>.yaml`,
`VOICES`'a ticari kullanıma açık bir ses.

## Ses motorları (hepsi yerel, ücretsiz, harici API yok)

| Diller | Motor | Lisans | Hız (4 çekirdek CPU) |
|---|---|---|---|
| es, pt, fr, hi | Kokoro-82M (kanalın İngilizce sesiyle aynı model) | Apache-2.0 | gerçek sürenin ~0,3 katı |
| de, ja | Piper; sesler: Thorsten (de), Kokoro Speech Dataset (ja) | Piper MIT, sesler CC0 | ~0,1–0,3 katı |
| ru, ar, tr, id | Chatterbox Multilingual (Resemble AI), kanalın İngilizce anlatıcısını örnek alır | MIT | ~5 katı (yavaş) |

- Ticari kullanıma kapalı (CC BY-NC) hiçbir ses kullanılmaz. Piper'ın Türkçe (dfki), Endonezce (news_tts), Hintçe
  (pratham/priyamvada) sesleri NC olduğu için seçilmedi. Chatterbox Hintçede rakamlı cümlelerde bozuk ses üretti;
  Hintçe bu yüzden Kokoro'da (daha yavaş konuşur, çeviri daha kısa yazılmalı).
- Endonezce için ayrı açık model yok: Chatterbox'ın Malayca modeli Endonezce metni okur (yazım ve söyleyiş çok yakın).
  Doğal bir Endonezyalıya biraz Malay aksanlı gelebilir.
- Chatterbox her çıktıya duyulmayan bir filigran (Perth) ekler; yapay ses olduğu zaten açıklamada belirtiliyor.
- Kalite: Kokoro/Piper dilleri net ve anlaşılır, tonlaması İngilizce sesten daha düz. Konuşma tanımayla ölçülen hata
  oranları (Korea Short, faster-whisper small): es/pt ~%4, de ~%5–10, ja ~%8, ru (Chatterbox) ~%3, id ~%6, tr ~%20,
  hi ~%22, ar ~%37 (Arapça ve Hintçede tanıyıcının kendi hatası da yüksek; sayılar kabaca).
- YouTube'un kendi **otomatik dublajı** (Studio → Ayarlar → İçerik → Otomatik dublaj) uygun kanallarda İngilizce
  videoları kendiliğinden bazı dillere dublajlar ve ücretsizdir. Bir dilde otomatik dublaj zaten varsa önce dinleyin:
  daha iyiyse onu bırakın, bizimkini yüklemeyin. Kendi dublajımızı yüklemek için o dildeki otomatik dublaj önce
  silinmelidir.

## Nasıl çalışır

1. Üretim oturumu `projects/<id>/translations/<dil>.yaml` yazar (V5 biçimi). Konuşulacağı için her bölüm İngilizceden
   en fazla ~%10 uzun olmalı; Japonca ve Hintçe sayılarında 億/万, अरब kullanılabilir.
2. `python -m hat ceviri <id> --dizin <paket>` rakam kapısı: rakamı değişen dil hiçbir çıktıya girmez.
3. `python -m hat dublaj <id> --dizin <paket>`:
   - Görüntü İngilizce anlatıma göre kesildiği için her bölümün çevirisi o bölümün İngilizce başladığı anda başlar.
   - Uzun gelirse önce motorun kendi hızıyla (en fazla ×1,2), sonra perdesi korunarak (atempo) en fazla ×1,3
     hızlandırılır; yine sığmazsa sonraki bölüme en fazla 0,6 sn taşar. Daha fazlası "çeviri uzun: <bölüm>" hatası
     verir → o bölümün çevirisini kısaltın.
   - Müzik ve efektler İngilizce sürümle birebir aynıdır (kod üretir, `render/<parça>.zamanlama.json`).
   - Çıktılar: `<anahtar>-dublaj.<dil>.m4a` (videoyla aynı uzunluk, -14 LUFS), `<anahtar>-altyazi.<dil>.srt`
     (dublajla eş zamanlı), `dublaj-raporu.md`. `--onizleme` dublajlı bir mp4 kopyası da yazar; `--denetle`
     konuşma tanımayla anlaşılırlığı ölçer.
4. Chatterbox dilleri uzun videoda yavaştır (8 dk'lık video için dil başına ~45 dk). Bu yüzden
   `.github/workflows/dublaj.yml` her dili ayrı işte paralel üretir: üretim oturumu `dublaj-is/<ad>` dalına
   `dublaj-is.json` + zamanlama dosyalarını iter, iş bitince yapıtları (`dublaj-<dil>`) indirir. Sır kullanmaz,
   YouTube'a hiçbir şey göndermez.

## YouTube'a ekleme

| Ne | Nasıl | Kota |
|---|---|---|
| Yerel başlık + açıklama (10 dil) | API: yeni videoda yayın aracı ekler; yayımlanmış videoda `Yerelleştir` iş akışı | 50 birim / video |
| Çeviri altyazıları | API (`captions.insert`); uzun videolarda 10 dil, Short'larda yalnız es + pt | 400 birim / dil |
| **Dublaj ses kanalı** | **Yalnız Studio** (YouTube Data API'de ses kanalı yükleme yok) | — |

Günlük kota 10.000 birim: bir uzun videonun 10 altyazısı 4.000 eder. `Yerelleştir` iş akışı kotayı aşacak altyazıyı
ertesi güne bırakır.

### Studio adımları (bilgisayardan, video başına dil başına ~30 sn)

Ön koşul: kanalda "Gelişmiş özellikler" açık olmalı (Studio → Ayarlar → Kanal → Özellik uygunluğu). Açık değilse
YouTube orada kimlik ya da video doğrulaması ister; bu adım kanal sahibinindir.

1. studio.youtube.com → sol menüde **Diller** (Altyazılar/Subtitles sayfası da olabilir).
2. Videoyu seçin → **Dil ekle** → dili seçin (zaten varsa o satırı kullanın).
3. "Dublaj" satırında **Ekle** → **Dosya seç** → `<anahtar>-dublaj.<dil>.m4a`.
4. **Yayınla**. O dilde otomatik dublaj varsa önce onu silin.

Ses dosyası videoyla "yaklaşık aynı uzunlukta" olmalı: araç süreyi videoyla karşılaştırır (en fazla 0,25 sn fark).

Bu adımlar tarayıcıdan da yapılabilir; kanal sahibi giriş yaptıktan sonra bir oturum tarayıcıda dosyaları tek tek
yükleyebilir (giriş ve "Yayınla" onayı kanal sahibinde).

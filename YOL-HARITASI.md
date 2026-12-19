# Yol haritası

Onaylı yol haritasının tamamı: Claude Doc "YouTube kanalı yol haritası: yapay zekâ yönetimli veri hikâyeleri". Bu dosya depodaki uygulama durumunu izler.

## Hafta 0 — kurulum (bu PR)
- [x] Özel depo ve Türkçe belgeler
- [x] Üretim hattı V0: veri indirici + kaynak kaydı, senaryo şablonu, rakam doğrulayıcı, yerel TTS (Kokoro), kodla animasyon, ffmpeg montaj, otomatik SRT, kodla küçük resim (3 varyant), yayın paketi
- [x] Kalite kapısı (kaynak, tekrar/şablon, anlatı yayı, yapay zekâ bildirimi, teknik)
- [x] Testler
- [x] 3 kanal adı + logo/kapak önerisi (`docs/KANAL-KIMLIGI.md`)
- [x] İlk 12 konu (`docs/KONULAR.md`)
- [ ] **Ekrem:** kanal adını seçmek, kanalı kendi Google hesabında açmak, telefon doğrulaması, iki adımlı doğrulama (~20 dk)

## Hafta 1–2 — pilotlar
- [x] Pilot 1 (güneş) uzun video + 3 Shorts, paket
- [x] Pilot 2 (kentleşme) uzun video + 3 Shorts, paket
- [ ] **Ekrem:** pilotları izleyip onaylamak, yüklemek (paketler: `paketler` dalı; rehber: paket içindeki `YUKLEME.md`)
- [ ] Kanal adı seçilince bitiş ekranına ad eklenip yeniden render

## Hafta 3–12 — düzenli üretim
- [ ] Haftada 1 uzun + 3 Shorts (konu sırası `docs/KONULAR.md`)
- [ ] Ses karşılaştırması: Kokoro ile Ekrem'in kendi ses klonu (ilk 4 video; Chatterbox, MIT)
- [ ] Harita sahnesi (Natural Earth, kamu malı) — coğrafya konuları için
- [ ] Aylık analiz rutini: Studio CSV → rapor

## Ay 3 sonu
- [ ] Karar raporu: ilk 12 videonun izlenme, tıklama oranı, izlenme süresi

## Bilinen sınırlar (V0)
- Bu oturum ourworldindata.org / worldbank.org / huggingface.co'ya erişemiyor; veri GitHub kopyalarından.
- Otomatik konuşma tanıma (ses ile metnin birebir eşleştiğini dinleyerek kontrol) yok; altyazı zamanlaması cümle düzeyinde TTS çıktısından ölçülüyor.
- Müzik yok.

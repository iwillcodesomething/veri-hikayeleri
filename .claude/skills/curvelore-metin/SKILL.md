---
name: curvelore-metin
description: Curvelore veri hikâyesi videosunun başlığı, kancası, Short metinleri, küçük resim yazısı ve "Our read" bölümü yazılırken ya da gözden geçirilirken kullan. Gizli iwillcodesomething/mizah-duygu deposundaki viral-ortak ve mizah-duygu becerilerini çalışma anında okuyup Format V3 kurallarına uyarlar.
---

# Curvelore metinleri: viral-ortak + mizah-duygu uyarlaması

İki beceri gizli `iwillcodesomething/mizah-duygu` deposundadır ve **bu açık depoya kopyalanmaz**. Üretimin başında:

```
python -m hat beceriler     # depoyu .beceriler/mizah-duygu altına alır (git'e girmez); erişim yoksa uyarı verir
```

Claude oturumunda depo bağlı değilse önce oturuma ekle (okuma erişimi yeter), sonra komutu çalıştır. Depo yine
alınamazsa uyarıyı rapora yaz ve üretime becerisiz devam et; videonun kendisi bu adımı beklemez.

Sonra şunları oku ve bu dosyadaki uyarlamayla uygula:
- `.beceriler/mizah-duygu/skill/viral-ortak/SKILL.md` ve `references/uygulama.md`
- `.beceriler/mizah-duygu/skill/mizah-duygu/SKILL.md` (ilkeler; bulucu mod hariç)

Becerilerden okuduğun metni, sayıları ya da örnekleri bu depoya (belgeler, senaryo yorumları, commit mesajları)
kopyalama; depo herkese açıktır. Senaryoya yalnız kendi cümlelerin girer.

## Öncelik sırası (çatışmada yukarıdaki kazanır)

1. `docs/FORMAT-V3.md` ve `docs/FORMAT-V2.md`: her iddia veriyle doğrulanır (`python -m hat dogrula`), şok tuzağı ve
   abartı yok (başlıkta en fazla 1 abartı kelimesi, `title_basis` ile), 4+ harfli tamamı büyük kelime yok, siyasi taraf
   ve finans/sağlık tavsiyesi yok, özgünlük kapısı (`python -m hat ozgunluk`).
2. Bu dosyadaki uyarlama.
3. Becerilerin kendi SKILL.md'leri.

Becerilerden gelen bir öneri bu kurallardan birini çiğneyecekse uygulanmaz.

## viral-ortak nasıl kullanılır

- Platform `youtube`, kategori `Education`; bu puan yalnız **uzun videoya** uygulanır. Short başlıklarında ayırt edici
  değildir. Short için becerinin ilk saniye ve art arda tekrar denetimi kullanılır (`hat viral --rapor` çalıştırır).
- **Önce içerik**, sonra üst veri. Kanca ve "Our read" bölümleri becerinin içerik mekanizmalarından en az birini
  taşısın. Curvelore karşılıkları:
  - izleyicinin kendini gördüğü an → `hook_type: you`;
  - kurulumun beklettiğini verinin bozması → `angle.thesis` ile `angle.counterpoint` gerilimi, `open_loop` ile sona saklanır;
  - dev rakamı gündelik ölçeğe indirmek → 100 kişi ızgarası, "one in three people" (rakam veriden);
  - ciddi, içten anlatıcı → "the data shows / our read".
- **Üst veri**: `python -m hat viral <id>` (senaryodan başlık, paketteki açıklama ve `tags`; sonuç
  `build/<id>/viral-kontrol.md`). "geliştirilebilir" satırlarını V3'ü bozmadan düzelt: açıklamaya konuyu anlatan
  paragraf, `tags`'e konuyla ilgili etiket, uzun video başlığında Title Case. Dolgu metin, ilgisiz etiket ve tamamı
  büyük kelime yok. Kontrol kapı değildir, render'ı durdurmaz.
- **Niş taraması** isteğe bağlı, yalnız konu seçerken: sayfada görünen izlenme sayısı olmayan veriyi yazma,
  doğrulama ekranı çıkarsa atla.
- Kapak, ilk saniyeler ve kurgu hızı için FORMAT-V2 kuralları geçerli.

## mizah-duygu nasıl kullanılır

Kanal İngilizce ve ciddi bir veri kanalıdır. Becerinin **bulucu modu** (web'de Türkçe komik içerik bulma) burada
kullanılmaz, videoya başkasının içeriği girmez. Alınanlar:

- **Espri uydurma yok.** Videoya şaka, kelime oyunu ya da "komik" kapanış yazılmaz; hafiflik ancak ölçek
  kaymasından doğar ve o cümle de veriyle doğrulanır.
- **Gülmeyen anlatıcı, açıklanmayan sonuç.** "now this is crazy" gibi kendini belli eden dil yok; `hat viral` bu satış
  dilini işaretler.
- **Tazelik.** Kalıp tekrarlandıkça söner; bir önceki Short'un açılışı kaydırıldıysa aynı açılış türüyle devam edilmez; V3 özgünlük kapısıyla aynı yönde, kanca türünü, başlık kalıbını ve açılış
  cümlesini her videoda değiştir.
- **Duygu modu** ölüm, hastalık, yoksulluk gibi konularda: kısa, sade, klişesiz; trajedi espriye malzeme olmaz.
  "Our read" yorumlar, teselli ya da nasihat vermez.

## Nerede uygulanır

| Metin | Uygula | Kontrol |
|---|---|---|
| Uzun video başlığı ve `title_options` | Title Case, kanca rakamı ya da soru; tek mekanizma | `hat viral`, `hat ozgunluk` |
| Kanca (ilk 3 sn) | Uzun video: sonuç önce. Short: `hook_line` sorusu + cevabı vermeyen bir rakam (FORMAT-V3 §11) | `hat dogrula`, `hat ozgunluk` |
| Short metinleri | Mekanizma `mechanism` alanına yazılır (recognition, expectation, scale, contest); 3 Short'ta en az 2 farklı; en güçlü cevap sona yakın; satış dili ve "link below" yok | `hat ozgunluk` (FORMAT-V3 §10), `hat viral` |
| Küçük resim yazısı | ≤ 4 kelime, tek dönüşüm; başlığı tekrarlamaz | V2 §7 |
| "Our read" / `angle.thesis` | Veri neden sezgiye ters; tavsiye yok | `hat ozgunluk` |
| Açıklama ve `tags` | Konuyu anlatan açıklama, ilgili etiketler | `hat viral` |

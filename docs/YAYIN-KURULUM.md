# YouTube yayın aracının kurulumu (tek seferlik)

Bu kurulumdan sonra Curvelore'a video yüklemek, küçük resim ve altyazı eklemek, yayın saatini ayarlamak ve
izlenme verisini okumak GitHub'daki iş akışlarıyla yapılır. Sizden her video için yalnız "yayınla" onayı istenir.

**Tahmini süre:** 20–30 dakika. Bilgisayardan (MacBook) yapmak en kolayı; telefondan da yapılabilir.
**Ücret:** Yok. Google Cloud projesi için ödeme bilgisi gerekmez; YouTube API ücretsizdir.

> Bu adımlar Google hesabınızda yapılır; şartları kabul etmek, izin vermek ve gizli değerleri GitHub'a girmek sizindir.
> Gizli değerleri (Client secret, refresh token) sohbete yazmayın; yalnız GitHub'daki sır alanlarına yapıştırın.

---

## 1. Google Cloud projesi aç (3 dk)

1. https://console.cloud.google.com adresini açın, **kanalın bağlı olduğu Google hesabıyla** giriş yapın.
2. Üstteki proje seçicisinden **Yeni proje** → ad: `curvelore-yayin` → **Oluştur**. (İlk kez giriyorsanız Google Cloud
   hizmet şartlarını kabul etmeniz istenir.)
3. Yeni projenin seçili olduğundan emin olun.

## 2. İki API'yi aç (2 dk)

**API'ler ve Hizmetler → Kitaplık**'ta sırayla arayıp **Etkinleştir**'e basın:

- **YouTube Data API v3** (yükleme, küçük resim, altyazı)
- **YouTube Analytics API** (izlenme raporu)

## 3. İzin ekranını kur ve "üretim"e al (5 dk)

Menüde **Google Auth Platform** (eski adı "OAuth izin ekranı"):

1. **Başlayın** → Uygulama adı: `Curvelore yayin` → destek e-postası: kendi adresiniz → **İleri**.
2. **Kitle (Audience): Harici (External)** → **İleri** → iletişim e-postası → politikayı kabul → **Oluştur**.
3. **Kitle** sayfasında **Test kullanıcıları → Kullanıcı ekle** → kendi Gmail adresiniz.
4. Aynı sayfada **Uygulamayı yayınla (Publish app)** → onaylayın. Durum **Üretimde (In production)** olur.

**Neden 4. adım önemli:** Uygulama "Test" durumunda kalırsa Google'ın verdiği yetki **7 gün sonra kendiliğinden düşer**
ve yükleme durur. "Üretimde" durumunda yetki kalıcıdır (6 ay hiç kullanılmazsa ya da siz geri alırsanız düşer).
Uygulama Google tarafından doğrulanmadığı için izin verirken bir kez "Google bu uygulamayı doğrulamadı" uyarısı görürsünüz;
uygulamayı yalnız siz kullandığınız için doğrulama başvurusu gerekmez (doğrulanmamış uygulama en çok 100 kullanıcıya açılır).

## 4. Kimlik bilgisi oluştur (3 dk)

**Google Auth Platform → İstemciler (Clients) → İstemci oluştur**:

- Uygulama türü: **Web uygulaması**
- Ad: `curvelore-github`
- **Yetkili yönlendirme URI'leri → URI ekle:** `https://developers.google.com/oauthplayground`
- **Oluştur** → çıkan **Client ID** ve **Client secret** değerlerini bir sonraki adımda kullanacaksınız
  (pencereyi kapatmadan önce kopyalayın; sonradan da İstemciler sayfasından görülebilir).

## 5. Refresh token al (5 dk, telefondan da olur)

1. https://developers.google.com/oauthplayground adresini açın.
2. Sağ üstteki **dişli** simgesi → **Use your own OAuth credentials** kutusunu işaretleyin →
   OAuth flow: **Server-side**, Access type: **Offline** → Client ID ve Client secret'ı yapıştırın → **Close**.
3. Soldaki **Step 1** kutusunun altındaki "Input your own scopes" alanına şu iki satırı **boşlukla ayırarak** yazın:

   ```
   https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly
   ```

4. **Authorize APIs** → Google hesabınızı seçin. Kanal bir marka hesabındaysa listeden **Curvelore** kanalını seçin.
5. "Google bu uygulamayı doğrulamadı" çıkarsa: **Gelişmiş → curvelore-yayin'e git (güvenli değil)** → izinlerin hepsini
   işaretleyin → **Devam**.
6. **Step 2** açılır → **Exchange authorization code for tokens** → çıkan **Refresh token** değerini kopyalayın.

Alternatif (Mac, terminal): İstemci türünü **Masaüstü uygulaması** seçip depodaki `tools/yetki_al.py` dosyasını
`python3 yetki_al.py` ile çalıştırın; tarayıcı açılır, izin verirsiniz, refresh token terminale yazılır.

## 6. Değerleri GitHub'a gir (3 dk)

GitHub'da `iwillcodesomething/veri-hikayeleri` → **Settings → Secrets and variables → Actions → New repository secret**.
Üç sır ekleyin (adlar birebir aynı olmalı):

| Ad | Değer |
|---|---|
| `YT_CLIENT_ID` | 4. adımdaki Client ID |
| `YT_CLIENT_SECRET` | 4. adımdaki Client secret |
| `YT_REFRESH_TOKEN` | 5. adımdaki refresh token |

Sırlar bir kez girildikten sonra GitHub'da bile tekrar görüntülenemez; yalnız iş akışları kullanır. Depo özel olduğu için
başkası çalıştıramaz.

## 7. Kanalı telefonla doğrula (1 dk, yapılmadıysa)

Özel küçük resim yüklemek için kanalın telefonla doğrulanmış olması gerekir: https://www.youtube.com/verify.
Studio'dan daha önce özel küçük resim yüklediyseniz bu adım zaten tamamdır.

## 8. İş akışlarını etkinleştir

GitHub, elle çalıştırılan ve zamanlanmış iş akışlarını yalnız varsayılan daldaki (`main`) dosyalardan tanır.
Bu yüzden araç, PR'lar `main`'e birleştirildiğinde kullanılabilir hâle gelir. Birleştirme onayı sizdedir.

## 9. İlk deneme

1. GitHub → **Actions → YouTube'a yükle → Run workflow**.
2. `paket_dali`: Claude'un verdiği paket dalı (örn. `paket/2026-12-20-earth-stops-growing`), **gercek işaretsiz** → Run.
   Bu deneme hiçbir şey yüklemez; paketi, sırları ve planı denetler.
3. Yeşil biterse kurulum tamam. Sonraki her videoda Claude size önizlemeyi ve yayın saatini gösterir, siz "yayınla"
   deyince yüklemeyi başlatır.

---

## Kota dolunca: yayın kuyruğu (V12)

Günlük kota 10.000 birim; Pasifik gece yarısı (İstanbul 11:00, yaz saatinde 10:00) sıfırlanır. Tahmini maliyet:
uzun video ~4.450 birim (11 altyazı × 400 + küçük resim 50), Short ~1.250 birim (en + es + pt). Video yüklemenin kendisi 3 Aralık 2026'dan beri ayrı kovada: günde 100 çağrı, ortak 10.000 birimden düşmez.
Bir paket tek güne sığmıyorsa onaylı paket kuyruğa eklenir:

```
python -m hat kuyruk --kuyruk kuyruk.json ekle <paket-klasörü> --dal paket/<ad> --zaman 2026-12-27T14:00 \
    --takvim v3 --onay "Ekrem 22.12 21:10: yayınla"
python -m hat kuyruk --kuyruk kuyruk.json durum      # hangi öğe hangi kota gününe düşüyor
```

`kuyruk.json` `kuyruk` dalına konur; "Yayin kuyrugu" iş akışı vadesi gelen paket dallarını indirir ve
`kuyruk calistir` yürütür. Daha önce `hat yayinla` ile yüklenmiş öğeler kuyrukta yeniden yüklenmez; yalnız sonuç
dosyasındaki uyarılarda eksik kalan adımlar (örn. "pt altyazısı yüklenemedi") kuyruğa girer. Her gün 11:20'deki
zamanlanmış çalışma `KUYRUK_OTOMATIK=evet` depo değişkeni yoksa yalnız deneme yapar.

## Sık karşılaşılanlar

- **`invalid_grant`**: Refresh token düşmüş. En sık neden uygulamanın "Test" durumunda kalması (3.4. adım). Yayınlayıp
  5. adımı yeniden yapın, `YT_REFRESH_TOKEN` sırrını güncelleyin.
- **Küçük resim yüklenemedi (403)**: 7. adım.
- **Erişimi geri almak**: https://myaccount.google.com/permissions → `Curvelore yayin` → Erişimi kaldır. Araç hemen durur.
- **Kota**: Proje başına günde 100 video yükleme ve diğer işlemler için 10.000 birim; haftada 4 video için fazlasıyla yeter.

## Google kuralları: neler doğrulandı (20 Aralık 2026)

Resmi sayfalardan kontrol edilenler:

- **Doğrulanmamış projelerin "özel" kilidi kalktı.** YouTube Data API değişiklik geçmişi, 2 Kasım 2026: "Videos uploaded
  through the videos.insert method from unverified API projects are no longer restricted to private viewing mode"
  (2020'deki kural geri alındı). Yani denetim başvurusu artık zorunlu değil. Denetim/kota formu yalnız daha fazla kota
  gerekirse kullanılır. (https://developers.google.com/youtube/v3/revision_history)
- **Kota:** videos.insert ayrı bir kova; varsayılan günde 100 yükleme. Diğer uç noktalar günde 10.000 birim.
  (https://developers.google.com/youtube/v3/getting-started, https://developers.google.com/youtube/v3/docs/videos/insert)
- **Zamanlama:** `publishAt` yalnız gizlilik `private` iken ve video hiç yayınlanmamışken ayarlanabilir; geçmiş bir
  zaman verilirse video hemen yayınlanır. Araç bu yüzden en az 15 dk ileri bir zaman ister.
  (https://developers.google.com/youtube/v3/docs/videos)
- **Sınırlar:** başlık 100, açıklama 5.000 karakter, ikisinde de `<` `>` olamaz; etiketler toplam 500 karakter.
  Küçük resim en çok 50 MB (JPEG/PNG); Shorts'a küçük resim, video işlendikten sonra yüklenebiliyor (3 Kasım 2026).
  Altyazı en çok 20 MB, zaman bilgisi zorunlu.
  (https://developers.google.com/youtube/v3/docs/thumbnails/set, https://developers.google.com/youtube/v3/docs/captions/insert)
- **Yapay içerik bildirimi:** `status.containsSyntheticMedia` alanıyla yapılır; bu kanalın grafik animasyonları ve
  sentetik anlatıcı sesi "gerçekçi" sayılmadığı için araç varsayılan olarak `false` gönderir.
- **Test durumunda 7 gün:** "Testing" durumundaki harici uygulamaların refresh token'ı 7 günde düşer; hesap başına
  istemci başına 100 refresh token sınırı vardır; 6 ay kullanılmayan token düşer.
  (https://developers.google.com/identity/protocols/oauth2, https://support.google.com/cloud/answer/15549945)
- **Doğrulanmamış uygulama:** doğrulanana kadar en çok 100 yeni kullanıcı; uyarı ekranı gösterir.
  (https://support.google.com/cloud/answer/7454865)
- **Analytics:** views, estimatedMinutesWatched, averageViewDuration, averageViewPercentage, subscribersGained ve
  izleyici tutma (audienceWatchRatio) API'de var. **Gösterim ve tıklanma oranı (CTR) API'de yok.**
  (https://developers.google.com/youtube/analytics/metrics)
- **OAuth Playground:** kendi istemcinizle kullanmak için "Web uygulaması" türü ve
  `https://developers.google.com/oauthplayground` yönlendirme adresi gerekir.
  (https://developers.google.com/google-ads/api/docs/oauth/playground)

Doğrulanamayanlar:

- `captions.insert` ve `thumbnails.set` için güncel birim maliyeti sayfalarda yazmıyor (eskiden 400 ve 50 birimdi);
  haftada 4 video için 10.000 birimlik günlük sınır yine çok rahat.
- "Gelişmiş → … uygulamasına git" uyarı ekranının birebir Türkçe metni Google'ın sayfalarında yok; yukarıdaki ifade
  ekranın bilinen hâlidir, küçük farklar olabilir.
- Google Cloud konsolundaki menü adları sık değişiyor ("OAuth izin ekranı" artık "Google Auth Platform" altında).
- Değişiklik geçmişi, YouTube'un bazı yüklemeleri hesap ayarlarına göre yine "özel" başlatabileceğini söylüyor. Araç
  gizliliği her zaman açıkça gönderdiği için bunun etkisi olmaması gerekir; ilk yüklemede Studio'dan kontrol edilecek.

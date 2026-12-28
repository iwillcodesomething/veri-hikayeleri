# Kararlar

Her karar: tarih, karar, gerekçe. Yeni kararlar en üste eklenir.

## 2026-12-20 — Kanal adı Curvelore

Kanal "Plot Twist Data" adıyla açılmıştı; aynı adlı başka kanallar olduğu için ad Curvelore oldu (Ekrem'in seçimi). Görsel dil korunarak yeni kapak ve profil üretildi. Kanal adı artık tek yerde, `data/channel.yaml` içinde; bitiş ekranı ve açıklamalardaki kanal satırı oradan okunur. Yayınlanmış iki pilot ve Shorts'ta kanal adı geçmiyor, yeniden yüklemeye gerek yok.

## 2026-12-19 — Hafta 0 kurulumu

**Depo adı geçici: `veri-hikayeleri` (özel).** Kanal adı seçilince yeniden adlandırılabilir (GitHub eski adı yönlendirir).

**Veri yalnızca resmi GitHub depolarından.** Bu bulut oturumu ourworldindata.org, api.worldbank.org ve huggingface.co adreslerine erişemiyor. Aynı veriler yayıncıların kendi GitHub depolarından alındı:
- Our World in Data enerji veri seti: `github.com/owid/energy-data` (CC BY 4.0). Depo arşivlendi; son güncelleme 27 Nisan 2026, Ember 2026 elektrik verisini (2025 yılı) içeriyor. Yeni sürüm OWID kataloğunda; erişim açılırsa oraya geçilir (sütun adları değişti, eşleme dosyası var).
- Dünya Bankası WDI kentleşme verisi: Gapminder Systema Globalis (`github.com/open-numbers/...`, CC BY 4.0). Kaynak alanında "World Development Indicators, World Bank" yazıyor.
- Her indirmede adres, SHA-256, boyut ve tarih `data/manifest.json`'a yazılır; kullanılan sütunlar `data/extracts/` altında depoya girer.

**Ses: Kokoro-82M, kokoro-onnx üzerinden.** Lisans doğrulaması: model ağırlıkları Apache-2.0 (hexgrad/kokoro deposundaki LICENSE ve README: "Apache-licensed weights, can be deployed anywhere from production environments to personal projects"); ONNX paketi kokoro-onnx MIT lisanslı. Ticari kullanım (para kazanan YouTube kanalı) serbest. Model dosyaları kokoro-onnx'in GitHub sürümünden indirilir (Hugging Face erişilemediği için). Seslendirme için espeak-ng (GPL-3) yalnızca ayrı bir araç olarak kullanılıyor; üretilen sesin lisansını etkilemez. Ses: `af_heart` (Kokoro'nun en yüksek puanlı İngilizce sesi).

**Animasyon: Manim yerine matplotlib.** Manim LaTeX, Cairo ve Pango ister; matplotlib tek pip paketiyle aynı işi görüyor ve her kareyi veriden çiziyor. Kareler doğrudan ffmpeg'e akıtılıyor (ara dosya yok), sahneler 4 çekirdekte paralel render ediliyor.

**Font: Inter / Inter Display (SIL OFL).** Sistemde yüklü değilse DejaVu Sans'a düşer; görünüm için Inter yüklenmeli.

**Müzik yok (V0).** Telif riski sıfır olsun diye videoda müzik yok. İsterseniz Studio düzenleyicisinde YouTube Ses Kitaplığı'ndan ekleyebilirsiniz (yükleme rehberinde adım var).

**Rakam doğrulama zorunlu ve kapı.** Anlatımda ve ekranda geçen her rakam bir "iddia"ya bağlanmak zorunda; iddia veriden yeniden hesaplanır ve yuvarlama toleransı içinde değilse üretim durur. Bu kurulumda doğrulayıcı üç gerçek hatamı yakaladı (Çin'in 2010 sıralaması, "pay her yıl arttı" iddiası — 1962'de küçük bir düşüş var — ve birkaç sıralama tahmini). Sınırı: eşleşme rakam metni üzerinden yapılıyor; aynı rakam iki farklı anlamda geçerse ikisini de aynı iddia karşılar. Sözcükle yazılan sayılar ("üç yıl") otomatik kontrol edilmez; yazarken bu yüzden önemli her rakam rakamla yazılır.

**Kare kare insan kontrolü hâlâ gerekli.** Render sonrası her bölümden bir kare (`onizleme-kareler.jpg`) incelendi. Bu kontrolde otomatik doğrulamanın yakalayamadığı bir anlatım hatası çıktı: Pilot 1'de "listedeki Pakistan" deniyordu ama Pakistan 11. olduğu için ilk 10'luk grafikte görünmüyordu. Grafik 11 ülkeye çıkarıldı ve kalite kapısına "vurgulanan her ülke grafikte görünüyor" kontrolü eklendi. Ayrıca altyazı-konuşma senkronu artık her render'da sessizlik analiziyle ölçülüyor (pilotlarda en kötü sapma ~34 ms).

**Paket teslimi: `paketler` dalı + Google Drive.** Actions bütçesi özel depolarda dolu; render bu oturumda yapıldı, CI'ya dayanılmadı. Yol haritasındaki birinci yol (GitHub Release) bu oturum türünde platform tarafından kapalı ("Creating, editing, or deleting releases is not permitted for this session type"). İkinci yol Google Drive denendi: bağlayıcı dosya başına ~7 MB sınırı koyuyor, 1080p uzun videolar (18–19 MB) sığmıyor. Sonuç: tam paketler (1080p) bu deponun ayrı `paketler` dalında; Drive'daki size özel "YouTube pilotlar v0" klasöründe 6 Short (yayın kalitesi), uzun videoların 720p önizlemesi, paket metinleri/küçük resimleri ve kanal kimliği var. İleride Release açılırsa `paketler` dalı silinebilir.

**Yapay zekâ bildirimi: gerekmiyor.** Gerçekçi olmayan grafik animasyon + yapay zekâ destekli senaryo + gerçek bir kişiyi taklit etmeyen sentetik anlatıcı sesi. Açıklama metninde yine de dürüstçe yazıyor.

**Pilot konuları.** Pilot 1 güneş enerjisi (2025'te ilk kez rüzgârı geçti), Pilot 2 kentleşme (2007 dönüm noktası). İki farklı tema ve iki farklı anlatı yapısı seçildi; kalite kapısı yapı benzerliğini 0.38 ölçtü (sınır 0.60), metin örtüşmesi 0.

## Format V2 (2026-12-20)

- **Neden yeni motor (Pillow) ve matplotlib değil:** Dikey ekranda dev yazı, kişi ikonları, dönen küre, kamera sarsıntısı ve kelime altyazısı gerekiyordu. Pillow ile kare başına 10–150 ms (küre ~500 ms), çizgiler 2× örneklenip küçültülerek pürüzsüz. matplotlib V1 için kaldı.
- **Ses:** `am_puck` (Kokoro, yerel). 10 sesle aynı cümlede perde değişkenliği ölçüldü; `am_puck` 6,1 yarım ton ile en canlısı (af_heart 4,8). Dış TTS API'si kullanılmadı.
- **Müzik:** İndirilen "telifsiz" müzik yerine kodla üretilen müzik seçildi: lisans belirsizliği ve Content ID eşleşmesi riski sıfır; çıktı CC0. Konuşma sırasında otomatik kısılır.
- **Veri:** Gapminder Fast Track (UN WPP 2024 tahmin + orta senaryo projeksiyon, CC BY 4.0), GitHub kopyası; ourworldindata.org bu oturumdan erişilemiyor. Varlık dosyasındaki `un_state` alanı kesite eklendi: "en düşük ülke" iddiaları bölgeleri (Hong Kong 0,72) dışarıda bırakır.
- **Harita:** Natural Earth 1:50m (kamu malı), koordinatlar 2 ondalığa yuvarlanıp `data/geo/` altına konuldu (1,4 MB).
- **Kapı eklemeleri:** kanca ≤ 2,5 sn, çekim ≤ 5,5 sn, ≥ 5 görsel türü, başlık dayanağı (`title_basis`), `rank strict` (eşitlikte 1. sayılmaz), dar sessizlik penceresiyle senkron ölçümü.

## Yayın aracı (kanal-yonetimi dalı)

- **Resmi YouTube Data API v3 + Analytics API, OAuth.** Ücretsiz; kanal sahibinin hesabında tek seferlik izin. Studio'yu taklit eden tarayıcı otomasyonu kırılgan ve YouTube şartlarına aykırı olacağı için seçilmedi.
- **Bağımlılık yok (urllib).** GitHub Actions'ta kurulum adımı gerekmez; testler sahte bir Google ile ağsız çalışır.
- **Varsayılan deneme modu.** Gerçek yükleme `--gercek` (iş akışında `gercek` kutusu) ister; zaman ya da gizlilik verilmeden gerçek yükleme reddedilir; zamanlı yüklemeler `private` + `publishAt` ile gider.
- **Çift yükleme koruması.** `yayin-sonucu.json` ve kanalın son 50 yüklemesindeki başlıklar denetlenir.
- **Büyük dosyalar parçalı dalda.** GitHub 100 MB'lik dosya sınırı ve LFS'in düşük ücretsiz kotası yüzünden paketler `paket/<ad>` dalına 95 MB parçalarla, SHA-256 bildirimiyle konur; ana dal büyümez, dal yayından sonra silinebilir.
- **Denetim başvurusu yok.** 2 Kasım 2026'dan beri doğrulanmamış API projelerinin yüklemeleri "özel" kilitlenmiyor (YouTube Data API değişiklik geçmişi).

## Metin becerileri (viral-ortak, mizah-duygu)

- **Çalışma anında okunur, kopyalanmaz.** `/plugin install` yalnız o oturumun makinesine kurar; salı/cuma üretimi her seferinde yeni oturumda çalışır, kurulum kaybolur. Beceri deposu gizli kalacağı için (Ekrem'in kararı, 20.12.2026) bu açık depoya kopya da konmadı: `python -m hat beceriler` her üretimde gizli depoyu `.beceriler/` altına alır (git'e girmez).
- **Uyarlama ayrı dosyada.** `.claude/skills/curvelore-metin/SKILL.md`; becerilerin metni ya da sayıları buraya yazılmaz. FORMAT-V3/V2 kuralları her zaman önce gelir.
- **`hat viral` kapı değil, danışma.** Üst verinin etkisi küçüktür; render'ı durdurmak yerine `build/<id>/viral-kontrol.md` yazar. Beceri deposu yoksa uyarıyla atlar.
- **Bulucu mod kullanılmaz, espri yazılmaz.** Kanal İngilizce ve ciddi; alınan, anlatım ilkeleri.

## Çok dilli dublaj (V11, 21.12.2026)

- **Tek video, çok ses kanalı.** Her dil için ayrı kanal ya da yeniden yükleme yerine YouTube'un çok dilli ses özelliği: izlenme tek videoda toplanır, kopya içerik riski yok. Ses kanalı API'de olmadığı için Studio'dan eklenir; altyazı ve yerel başlık/açıklama API ile.
- **Yerel, ücretsiz, ticari kullanıma açık sesler.** Kokoro (Apache-2.0: es, pt, fr, hi), Piper CC0 sesleri (de, ja), Chatterbox Multilingual (MIT: ru, ar, tr, id). NC lisanslı sesler (Piper tr/id/hi, MMS, XTTS) para kazanan kanalda kullanılamaz. Ücretli bulut seslendirme yok.
- **Çeviriyi üretim oturumu yazar, makine çevirisi modeli yok.** Rakam kapısı (V5) Japonca 億/万 ve boşluklu binlikleri de okur.
- **Görüntü İngilizce zamanına bağlı kalır.** Çeviri bölüm başına sığdırılır (×1,3'e kadar hızlandırma, 0,6 sn taşma); sığmazsa çeviri kısaltılır. Böylece tek video dosyası bütün dillerde geçerli.
- **Kota.** captions.insert 400 birim: Short'lara yalnız es + pt altyazısı; uzun videolara 10 dil. Yerel başlık/açıklama hepsine.

## Yayın kuyruğu (V12, 22.12.2026)

- **Neden kuyruk:** 22 Aralık salı paketi (1 uzun + 6 Short, ~23.000 birim) üç güne yayıldı; kalan öğeler elle ve
  tek seferlik hatırlatıcılarla gönderildi, since-2000'in pt altyazısı kota yüzünden düştü. Kuyruk bunu dosyada tutar.
- **Adım adım durum:** video, her altyazı ve küçük resim ayrı adım; kesilen iş kaldığı adımdan sürer. Videonun
  kendisi yüklendiyse ertesi gün yalnız eksik adımlar gider (videos.insert tekrar edilmez).
- **Çift yüklemeye üç kilit:** kuyruk kaydı, paketin `yayin-sonucu.json`'ı (yayın aracıyla ortak) ve kanaldaki son 50
  başlık. İki iş akışı aynı kilit grubunda (`youtube-yukleme`).
- **Bütçe 9.000:** 10.000'in 1.000'i haftalık rapor, düzen ve yerelleştirmeye bırakıldı. Defter tahminidir; asıl
  işaret API'nin `quotaExceeded` cevabıdır, o gelince günün kalanında hiçbir istek gönderilmez.
- **Kaçan yayın zamanı:** tam gün kaydırılır (saat aynı kalır), notlara yazılır. Video hiçbir zaman zamanından önce
  açılmaz; zamanlı yükleme her zaman `private` + `publishAt`.
- **Otomatik çalışma kapalı başlar:** kuyruğa yalnız onay kaydı olan öğeler girer, ama zamanlanmış gerçek çalışma
  yine de `KUYRUK_OTOMATIK=evet` depo değişkenine bağlı; açmak Ekrem'in kararı.

## Ön kontrol (V13, 22.12.2026)

- **Neden:** 22 Aralık 09:30'daki zamanlanmış yeniden deneme, oturumun GitHub erişimi geçersizken başladı; sorun
  ancak "video dosyasına ulaşılamadı" olarak ortaya çıktı. Ön kontrol işin ilk adımıdır ve aynı durumu ilk satırda
  "GitHub oturumu geçersiz" diye adlandırır.
- **`git ls-remote`, API değil:** yalnız okuma, kota ve ek izin yok; kimlik istemi kapalı (`GIT_TERMINAL_PROMPT=0`),
  oturum sorusunda takılmaz. Hata metni oturum / depo görünmüyor / ağ diye ayrılır; çözüm satırı buna göre.
- **Beceri deposu uyarıdır, hata değil:** `hat viral` danışma amaçlı; erişilemezse üretim sürer.
- **Disk eşiği:** üretim 6 GB (uzun video ara kareleri + ses), yükleme paketin 3 katı (parçalar + birleştirilmiş dosya).

## Short tutma deneyi (V14, 22.12.2026)

- **Ek API yok:** araç haftalık rapor JSON'unu okur; haftalık iş akışında raporun hemen ardından çalışır.
- **Olgunluk süzgeci:** Analytics 2–3 gün gecikmeli; 3 günlük olmayan Short'lar sayılmaz.
  Az izlenmeli videoların yüzdesi gürültülü olduğu için 30 izlenme alt sınırı var.
- **"Fark var" ölçütü 2 standart hata:** küçük örneklemde kesin istatistik iddiası yerine sade ve tekrar edilebilir.

## Uzun video tutma (V15, 22.12.2026)

- **Ek API yok:** haftalık rapor + V1'in `tutma.json` eğrisi; 30. ve 90. saniyede kalan izleyici eğriden okunur.
  7 günlük olmayan ve 50 izlenmenin altındaki uzun videolar sayılmaz.
- **V15 kuralları önce uyarı:** cuma üretimi durmasın diye kapıda uyarı; iki hafta veriyle sonra hata yapılabilir.
- **İlk bulgu:** 22 Aralık uzun videosu "45 Countries Outlive America…" başlıktaki 45'i ilk kez 2:26'da söylüyor
  (ilk 30 sn'de 12.434 $, 77,6 ve 84,2 var). 77. saniyedeki soru yeniden kanca kuralını karşılıyor. Sonraki
  senaryolarda başlık rakamı kancaya alınmalı.

## Dil getirisi (V16, 22.12.2026)

- **Ülke vekili, dürüst etiketle:** Analytics API'de altyazı ya da ses dili kırılımı yok. Ülke kırılımı tek açık veri;
  yalnız dilin açık çoğunluk olduğu ülkeler sayılır (İsviçre, Belçika, Kanada gibi çok dilli ülkeler dışarıda).
- **Maliyet git'ten:** dublaj işleri raporlarını zaten `dublaj-cikti/*` dallarına yazıyor; GitHub API'si ya da
  Actions süreleri okunmadı. Haftalık iş akışı bu dalları sığ (depth 1) alır.
- **Bırakma kuralı dublaj içindir:** yerel başlık ve altyazı neredeyse bedava (kota dışında); düşük paylı dilde
  bile kalır. Bırakılan, dublaj sesi üretimidir.

## "Vay be" puanı (V17, 22.12.2026)

- **Puan bir sayım:** beş evet/hayır ölçütü; iki oturum aynı konuya aynı puanı verir. Serbest 1–5 yargısı
  kalibre edilemezdi.
- **Kayıt ayrı dosyada, başlıkla eşlenir:** senaryo biçiminden bağımsız; haftalık rapordaki başlıkla birebir eşleşir.
- **Geriye dönük puan yok:** daha önce yayımlanan Short'ların izlenmesi bilindiği için onlara şimdi puan vermek
  sonucu kendisi üretir. Kayıt boş başladı.

## Karar raporu (V18, 22.12.2026)

- **Kararlar kurala bağlı:** her konu için eşik yazılı (docs/OLCUM-V14-V18.md §V18); rapor yorum yapmaz, kuralı
  uygular. Kanal eşikleri Ekrem'e verilen 4 haftalık tahmine (20–100 abone) göre kuruldu.
- **YPP hızı iki rapordan:** Analytics 12 aylık toplamı veriyor; haftalık hız ardışık iki raporun farkı. Tek raporla
  hız hesaplanmaz, "tahmin" etiketi doğrusal hesabı işaret eder.
- **Her hafta çalışır:** 19 Ocak'ı beklemeden her pazartesi `karar-raporu.md` yazılır; 19 Ocak'taki karar
  görüşmesi aynı dosyaya dayanır.

## Senaryoda başlık rakamı (V19, 22.12.2026)

- **Render öncesi, tahmini zamanla:** ~150 kelime/dk × `long_speed`. Sağlık videosunda tahmin kancayı 83. sn'de,
  gerçek altyazı 77. sn'de buldu; ±10 sn'lik fark 75–105 sn penceresi için yeterli. Ses girişi (Ekrem) eklenirse
  zamanlar 10–20 sn kayar; kesin denetim render sonrası V15'tir.
- **Uyarı, hata değil:** cuma üretimi durmaz; sonuç `hat ozgunluk` çıktısında görünür.

## Radar: aile performansı (V21, 22.12.2026)

- **Endeks türüne göre:** Short ve uzun videonun günlük izlenmesi kendi türünün ortancasına bölünür; böylece çok
  Short'lu bir aile haksız öne çıkmaz.
- **Sınırlı etki (×0,7–×1,5, en az 3 olgun video):** az veriyle tek bir viral Short bütün radarı çevirmesin. İlk
  ölçümde (21.12) şehir ve güneş Short'ları diğerlerinin 3–8 katıydı; bu çarpan onları en çok ×1,5 öne alır.
- **Takvime 9 yeni kayıt:** yüksek gelirli ailelerden (work, tech, health, money) yayın ve BM günleri; aylar
  geçmiş yıllara göre yaklaşıktır.

## Short kuralları ve kalma ölçüsü (27.12.2026)

- **Tek kesin kural bağlantı:** yalnız YouTube'un kendi belgesine dayanan kural kapıyı durdurur. Süre, cevap sırası ve
  kapanış kuralları 2–8 Short'a dayanıyor; uyarır ve 19 Ocak'ta gözden geçirilir.
- **Kalma ölçüsü eklendi:** haftalık kurallar "Short girişleri tutuyor, kalıp korunsun" diyordu, oysa izleyicinin
  %35–84'ü ilk saniyelerde kaydırıyordu. Neden: tutma eğrisi ve ortalama izleme yalnız kalanları sayıyor (veriden
  çıkarım; Google belgesinde Short için ayrıca yazmıyor).
- **İzleme yüzdesi %100'de kesilir:** tek bir açık ekranın döngüsü deneyi "SÜRDÜR"e çevirebilirdi.
- **Kapanış kartı çekim dizisi benzerliğinden çıktı, sınır aynı (0,60):** kart her Short'ta aynı ve YouTube aynı kapanışa
  izin veriyor; 6–7 çekimlik Short'ta tek başına 0,17'ye kadar benzerlik ekliyordu. İçerik çekimlerinin denetimi sürüyor.
- **Hazır üç paket (29 Aralık, 1 ve 5 Ocak; 20 Short) yeni kurallara göre kısaltıldı.** Rakam eklenmedi. 26 Aralık
  paketi onaylandığı gibi kaldı ve karşılaştırma grubu oldu.

## Günde iki ölçüm, hedef haftada 1.000 izlenme (28.12.2026)

- Kanal sahibinin hedefi haftada en az 1.000 yeni izlenme; önce gerçek sayıda neyin tuttuğuna bakılır, beceri deposu ikinci
  sırada. İlk ölçüm: 730 (21–28 Aralık), bunun 351'i yalnız 21 Aralık'tan.
- Ölçüm ayrı dalda (`olcumler`) durur: ana dal kirlenmez, günlük denetim YouTube'a erişmeden okuyabilir. Dal herkese açık
  olduğu için zamanlanmış ve gizli videolar yazılmaz.
- 29 Aralık paketinde nüfus Short'ları güneş Short'larıyla yer değiştirdi (deneme, karar 8 Ocak:
  `docs/SALI-PAKETI-2026-12-29.md`).

## Short açılışı ve konu sırası (28.12.2026)

- **Boş ilk kare kusur sayıldı ve kapıya bağlandı:** 17 Short'un 13'ü boş açılıyordu. Etkisinin büyüklüğü bilinmiyor ama
  boş karenin savunulacak yanı yok; ölçüm beklenmedi.
- **Dört değişiklik aynı anda:** kural "her seferinde tek değişiklik"ti. Burada ayrıldık çünkü her birinin kendi ölçüsü var
  (kalma, 8. sn / 3. sn, son 3 sn, 48 saatlik izlenme). Hangi Short'ta ne olduğu `data/deney/short-degisiklikleri.yaml`'da.
- **Nüfus Short'ları yedeğe:** 1 Ocak'ta üç doğurganlık Short'u en zayıf konuyu tekrarlıyordu; güneş ve şehir öne geldi.
- **Akışa hiç girmeyen 5 Short için neden bulunamadı;** uydurma bir kural eklenmedi.

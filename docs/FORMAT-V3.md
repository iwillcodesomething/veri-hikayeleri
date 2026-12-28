# Format V3: para kazanmaya göre ayarlanmış Curvelore

**Neden:** V2 izleyiciyi durdurmayı hedefliyordu. V3 aynı motoru (sesler, müzik, görsel türler, rakam doğrulama) kullanır
ama iki şeyi hedefler: (1) YouTube İş Ortağı Programı'na (YPP) girmek için gereken **uzun video izlenme saatini**
toplamak, (2) başvuru incelemesinde kanalın **seri üretim** gibi görünmemesi. V2 kuralları (FORMAT-V2.md) V3'te de
geçerlidir; bu belge yalnız eklenen ve değişen kuralları yazar.

Hiçbir kural bir sonucu garanti etmez. Aşağıdaki rakamlı hedefler hesap ya da tahmindir; gerçek sonuç izlenme raporuyla
ölçülür.

## 1. YouTube'un kuralları (kaynaklı özet, 20 Aralık 2026'da okundu)

**Eşikler** ([YPP genel bakış](https://support.google.com/youtube/answer/72851?hl=en-GB),
[genişletilmiş YPP](https://support.google.com/youtube/answer/13429240?hl=en)):
- Reklam geliri için, **1 Şubat 2027'den itibaren yeni başvurularda**: **1.000 abone + son 365 günde 8.000 nitelikli
  herkese açık izlenme saati**, ya da **1.000 abone + son 90 günde 20 milyon nitelikli Short izlenmesi**
  ([YouTube Yardım, 28 Aralık 2026'da okundu](https://support.google.com/youtube/answer/12843009)). 31 Ocak 2027'ye
  kadar eşik 4.000 saat ya da 10 milyon Short izlenmesiydi; kanal o tarihe yetişemeyeceği için hedef yeni eşik.
  Shorts Creator Pool'dan aylık kazanç için son 90 günde 10 milyon Short izlenmesi sürdürülmeli. Değerler `hat/ypp.py`.
- Shorts akışındaki izlenme **saat eşiğine sayılmaz**. Short'lar saate değil, uzun videoya izleyici ve abone getirmeye
  yarar.
- Alt kademe (500 abone, 90 günde 3 yükleme, 3.000 saat ya da 3 milyon Short izlenmesi; 2027 değişikliğinden etkilenmez) yalnız üyelik, Super Thanks,
  alışveriş gibi özellikleri açar; **reklam geliri vermez**.
- İnceleme **kanalın bütününe** bakar; genelde yaklaşık 1 ay sürer. Eşiği geçmek kabul anlamına gelmez. Reddedilirse
  21 gün içinde itiraz ya da 30 gün sonra yeniden başvuru; sonraki retlerde 90 gün beklenir.

**"Inauthentic content" (eski adıyla "repetitious content")**
([YPP para kazanma politikaları](https://support.google.com/youtube/answer/1311392?hl=en); Temmuz 2026'daki yeniden
yazım: [TechCrunch](https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/),
[Tubefilter](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/)):
1. **Jenerik, tekrarlayan, şablonla yapılmış içerik:** "şablonla yapılmış gibi görünen" ya da birkaç videodan sonra
   birbirinin aynısı hissi veren videolar; az anlatı, yorum ya da eğitici değer taşıyan slayt gösterileri; "seri üretim
   izlenimi veren" jenerik şablonlu yapay zekâ içeriği. **İzin verilen:** aynı giriş ve kapanış, içeriğin büyük kısmı
   farklıysa.
2. **Tatmin etmeyen ya da itici içerik:** duygusal manipülasyon formülüne dayanan, izlenme için şok etmeye yönelik,
   tutarlı bir anlatısı olmayan içerik.
3. **Hassas konularda yapay zekâ personası:** sağlık, hukuk, finans ya da siyasette insan uzman gibi tavsiye veren yapay
   zekâ "doktor / danışman / sunucu". Bu tür içerik yükleyen kanallar para kazanamaz.

Tubefilter'a göre Temmuz 2026 değişikliği yeni yasak eklemedi, kuralları üç başlıkta topladı. Kaynaklar sentetik anlatıcı
sesini ya da veri/animasyon kanallarını ayrıca yasaklamıyor; belirleyici olan **özgün yorum ve kanaldaki çeşitlilik**.
Bu yüzden V3'ün iki ekseni var: uzun video saati (§2) ve özgünlük (§3).

## 2. Uzun videoya ağırlık

**Hesap (söz değil):** 8.000 saat = 480.000 dakika. 12 dakikalık bir videoda ortalama %35 izlenirse izlenme başına
≈ 4,2 dk; eşik için 12 ayda ≈ 114.000 uzun video izlenmesi gerekir. Bu, haftada 2 uzun videoyla video başına ortalama
≈ 1.100 izlenme demek. Ortalama izleme süresindeki her dakika, gereken izlenme sayısını doğrudan düşürür.

Kurallar (kapı kontrol eder, `hat/ozgunluk.py`):
- **Süre 10–14 dk hedef**, kapı 9–16 dk (V2: 8–12). Hedef, 1.500–2.100 kelime (`long_speed: 1.0` ≈ 150 kelime/dk).
- **En az 6 bölüm; hiçbir bölüm 2,5 dk'yı geçmez.** Her bölüm rakam ya da soruyla açılır (V2 kuralı).
- **V15: başlıktaki ana rakam ilk 30 sn'de söylenir; 75–105 sn arasında yeniden kanca** (soru ya da "But here's
  …" gibi ilerisini vaat eden cümle). Kapı bunları altyazının gerçek zamanlamasıyla denetler, şimdilik **uyarı** verir
  (`hat/uzun_tutma.py`; paket için `python -m hat uzun-tutma --kontrol <klasör>`). Hedef: ortalama izlenme ≥ %25.
  V19: aynı kurallar render öncesi `hat ozgunluk` adımında, senaryodan tahmini zamanla da uyarı verir (Short
  başlığındaki rakamın ilk ~3 sn'de geçmesi dahil); render beklemeden senaryo düzeltilir.
- **Açık döngü (`open_loop`):** İlk %20'de bir soru ya da söz verilir ("At the end you'll see the one country that
  breaks this pattern"), son üçte birde cevaplanır. İzleyicinin sona kadar kalma sebebi budur.
- **Short'lar uzun videoya yönlendirir, ama tıklanamayan bağlantıya söz vermeden (§10):** kapanış kartında
  `text: "Full video on our channel"`, `button: "WATCH"`; anlatım kısa bir soruyla biter. Yayın aracının açıklamaya
  eklediği "Full story: youtu.be/…" satırı Shorts'ta tıklanmaz. Tıklanan tek yol Studio'daki **"İlgili video"** alanıdır;
  API'de yok ve gelişmiş özellik ister.
- **Yayın sırası değişti:** önce uzun video, sonra 3 Short sonraki günlere yayılır; böylece her Short yayın anında
  uzun videoya bağlantı verebilir. (V2'deki "önce Short ile kanca testi" sırası bırakıldı.)
- **Bitiş ekranı ve oynatma listesi:** Bitiş ekranı API'de yok. Uzun videonun son kartı en az 8 sn kalır ki Studio'da
  "en uygun video" bitiş ekranı eklenebilsin. Konu ailesine göre oynatma listeleri izlenme süresini uzatır; yayın aracına
  sonraki adımda eklenebilir.

## 3. Seri üretim görüntüsünden kaçmak

### 3.1 Her videoda zorunlu alanlar (senaryo, `format: v3`)

| Alan | Ne | Kapı |
|---|---|---|
| `family` | money, health, work, tech, energy, population, other | seçili olmalı |
| `angle.thesis` | Verinin bize söylediği, bizim cümlemiz (ör. "The US does not buy longer lives with more money; the gap opens before age 50.") | dolu olmalı; açıklamaya "Our take:" diye girer |
| `angle.counterpoint` | Bu yoruma en güçlü itiraz ve neden yine de bu sonuca vardığımız | dolu olmalı |
| `take` rolü | Anlatımda en az 2 "Our read: …" bölümü, biri ikinci yarıda. Rakamın ne demek olduğunu yorumlar, tavsiye vermez | ≥ 2 |
| `caveat` rolü | Verinin sınırı (V2'de uyarıydı, V3'te zorunlu) | ≥ 1 |
| `open_loop` | `promise` ve `payoff` bölüm kimlikleri | konumlar §2 |
| `hook_type` | number, versus, question, map, countdown, timeline, you | bir önceki uzun videodan farklı |
| `thumbnail_pattern` | big_number, versus, map, before_after, chart, question, rank | son 2 uzun videodan farklı |
| `look` | görsel tema: gece, murekkep, bordo, grafit, gunes (`hat/v2/style.py`) | bir önceki uzun videodan farklı |

### 3.2 Önceki videolarla benzerlik kontrolü

Her bitmiş video **özgünlük kaydına** yazılır: başlık ve başlık kalıbı, küçük resim/kapak parmak izi (dHash), kanca türü,
tema, çekim dizisi, açılış kelimeleri, anlatımın 6-gram özeti. Kayıt ortak klasörde durur ki her haftalık çalışma tüm
eski videoları görsün: `HAT_OZGUNLUK=/mnt/project-files/youtube/ozgunluk-kaydi.json` (depodaki
`data/ozgunluk-kaydi.json` yayındaki ilk 13 videoyla başlatılmış kopyadır).

| Kontrol | Sınır |
|---|---|
| Anlatım metni örtüşmesi (6-gram Jaccard), aynı türdeki her eski videoyla | < 0,03 |
| Çekim dizisi benzerliği (Short'ta kapanış kartı sayılmaz: aynı kapanışa YouTube izin veriyor) | < 0,60 |
| Açılış cümlesinin ilk 8 kelimesi | hiçbir eski videoyla aynı değil |
| Başlık benzerliği (kelime düzeyi) | < 0,70 |
| Başlık kalıbı (soru, karşılaştırma, "you", rakamla başlayan, iki parçalı, düz cümle) | son 2 uzun videodan farklı |
| Küçük resim/kapak parmak izi | eski her görselden ≥ 12/64 bit farklı |
| Aynı projedeki Short kapakları | birbirinden ≥ 8/64 bit farklı |
| Short başlıkları | 3 Short tek kalıpta olmaz |

Not: Kaydı başlatırken iki pilotun küçük resimleri arasında yalnız 13 bit fark çıktı (aynı şablon) ve yayındaki 3 uzun
videonun başlığı da aynı kalıpta ("düz cümle"). V3 kapısı bundan sonra bunu engeller.

### 3.3 Manipülasyon ve persona yasağı

- Başlıkta en fazla **1 abartı kelimesi** (disappearing, collapse, crisis, shocking…; liste `SENSATIONAL`), o da
  `title_basis` ile veriye dayanmalı. 4+ harfli büyük harf kelime yok (US, UN, GDP gibi kısaltmalar hariç).
- Korku ve şok için konu seçilmez; her video bir soruya cevap verir ve bir sonuca varır.
- **Anlatıcı kimse değildir:** isimli bir sunucu karakteri yok, "I'm a doctor / as a financial advisor / as an expert"
  gibi cümleler kapıdan geçmez. Anlatım "the data shows / our read" diliyle konuşur.
- **Para ve sağlık konularında** açıklamaya kendiliğinden şu satır eklenir: "This video describes public data. It is not
  financial, medical or legal advice." Videoda bireysel tavsiye ("you should buy / take / invest") olmaz.

## 4. Ekrem'in sesi için yuva (isteğe bağlı)

Gerçek bir insanın kısa girişi, kanalın arkasında bir kişi olduğunu gösterir ve "seri üretim" izlenimini en çok azaltan
adımdır. Zorunlu değildir; dosya yoksa video aynen üretilir.

- Senaryoda `voice_intro.say`: Ekrem'in okuyacağı 1–2 cümle (10–20 sn, rakam yok; rakam olursa doğrulama ister).
  Örnek: "I'm Ekrem. I build these from open data, and this one surprised me more than any so far."
- Ekrem telefonla kaydedip sohbete gönderir; dosya `projects/<id>/ses/giris.m4a` (ya da wav, mp3, ogg…) olarak konur
  veya `voice_intro.file` ile tam yol verilir.
- Üretim dosyayı bulursa kancadan hemen sonra yerleştirir (rol `intro`), sesi tepe −1 dBFS'e getirir, müzik ses altında
  kısılır, altyazıya `say` metni girer. Görsel: `voice_intro.visual` ya da kanca görseli.
- Para/sağlık konularında kapı ses girişi yoksa ⚠️ uyarı yazar (kaldırmaz).
- Gerçek ses olduğu için yapay zekâ bildirimi değişmez ("Altered or synthetic content" = No; gerçekçi sentetik insan yok).

## 5. İyi ödeyen konular

Reklam veren talebi para, iş, sağlık ve teknoloji konularında daha yüksektir ve ABD/İngiltere izleyicisi en çok
kazandıran kitledir (genel sektör bilgisi; kanalımız için gerçek oranı ancak YPP sonrası Studio gösterir, tahmin).
Kurallar:
- Konu aileleri öncelik sırasıyla: **health, money, work, tech**, sonra energy ve population (`docs/KONULAR.md`).
- Her konu bir veri hikâyesidir: karşılaştırma, değişim, şaşırtıcı sıra. Bireysel finans tavsiyesi, ürün ya da yatırım
  önerisi, siyasi taraf yok. Sağlık konularında ülke ve nüfus düzeyinde veri; kişisel sağlık önerisi yok.
- Her iddia veriyle doğrulanır (V2 kuralı), kaynak açıklamada yazılır.

## 6. Senaryo şablonu (yeni alanlar)

```yaml
id: v3-<konu>
format: v3
family: health
hook_type: versus
thumbnail_pattern: versus
look: murekkep
angle:
  thesis: "..."
  counterpoint: "..."
open_loop: {promise: s1b, payoff: s9a}
voice_intro:                    # isteğe bağlı
  say: "I'm Ekrem. ..."
  # file: /mnt/project-files/youtube/ses/v3-<konu>/giris.m4a
long:
  title: "..."
  segments:
    - {id: s1a, role: hook, chapter: "...", say: "...", visual: {...}}
    - {id: s5a, role: take, say: "Our read: ...", visual: {...}}
    - {id: s8a, role: caveat, say: "...", visual: {...}}
shorts:
  - id: short-1-...
    mechanism: contest            # recognition | expectation | scale | contest (§10)
    segments:
      - ...                       # en güçlü cevap sona yakın: role: payoff
      - {id: end, role: close, say: "<en çok 8 kelime>", visual: {type: endcard, text: "Full video on our channel", button: "WATCH"}}
```

## 7. Komutlar

```
export HAT_OZGUNLUK=/mnt/project-files/youtube/ozgunluk-kaydi.json
python -m hat dogrula <id>        # rakamlar
python -m hat ozgunluk <id>       # render öncesi V3 kuralları + önceki videolarla benzerlik (çıkış 0 = geçti)
python -m hat uret <id>           # son çıktı; kapı geçerse özgünlük kaydı kendiliğinden güncellenir
python -m hat ozgunluk-kaydet <id> --kucuk-resim <parça>=<png>   # elle kayıt (ör. dışarıdan gelen video)
```

## 8. Ölçüm

Haftalık izlenme raporu (`raporlar` dalı, `son.md`) artık en üstte **son 12 aydaki uzun video izlenme saatini ve aboneyi
eşiğe göre** gösterir (tahmini; kesin sayı Studio → Kazanç). Karar kuralları `docs/OLCUM-VE-KONU-SECIMI.md`'de; V3'te
konu ailesi seçiminde ağırlık **uzun videonun ortalama izleme süresi**ne verilir.

## 9. Metin becerileri: viral-ortak ve mizah-duygu

İki beceri gizli `iwillcodesomething/mizah-duygu` deposundadır ve bu açık depoya kopyalanmaz. Üretim oturumu başta
`python -m hat beceriler` ile depoyu (main) `.beceriler/` altına alır (`.gitignore`'da). Veri hikâyesine uyarlama
`.claude/skills/curvelore-metin/SKILL.md`'dedir. **Başlık, kanca, Short metinleri, küçük resim yazısı ve "Our read"
yazılırken bu uyarlama uygulanır.** Depo erişilemezse uyarı verilir ve üretim becerisiz devam eder.

Öncelik: bu belgedeki ve FORMAT-V2'deki kurallar her zaman önce gelir. Her iddia veriyle desteklenir, şok tuzağı ve
abartı yok, siyaset ve finans/sağlık tavsiyesi yok, benzerlik kapısı geçilir. Becerilerden alınanlar:

- **viral-ortak:** önce içerik mekanizması, sonra üst veri (açıklama, etiket, başlık yazımı).
  `python -m hat viral <id> --rapor <raporlar klasörü>` kontrol eder; **kapı değildir**, render'ı durdurmaz. Üst veri
  puanı Short başlıklarına uygulanmaz (yayındaki Short'ları ayırt etmedi); Short'ta açılış ve art arda tekrar denetlenir.
- **mizah-duygu:** espri uydurulmaz, bulucu mod bu kanalda kullanılmaz. Alınan: ciddi ve içten anlatıcı, sonucu
  açıklamamak, kalıbı tekrarlamamak, hassas konularda sade dil. `hat viral` satış dilini işaretler.
- Becerilerden okunan metin, sayı ve örnekler bu depoya yazılmaz.

## 10. Short kuralları (27 Aralık 2026 izlenme incelemesi)

Eşikler, istisna listesi ve tarih `data/deney/short-kurallari.yaml`'da; denetim `hat/short_kurallari.py` (render öncesi
`hat ozgunluk`, üretimde kalite kapısı). İlk uygulama: 29 Aralık 2026 üretimi.

| Kural | Düzey | Dayanak |
|---|---|---|
| "Link below / full story below" yok (anlatım ve kart) | **Kesin**, kapıyı durdurur | Shorts açıklaması ve yorumlarındaki adresler [tıklanamaz](https://support.google.com/youtube/answer/13748639); [İlgili video](https://support.google.com/youtube/answer/14075157) gelişmiş özellik ister. Raporda Short'lardan uzun videoya geçen izlenme: %0 |
| Kapanış ≤ 8 kelime | Deneme | Hollanda Short'unda kapanış kartı kalan izleyicinin yaklaşık dörtte birini, Kore Short'unda üçte ikisini kaybettirdi (2 Short) |
| Son cevaptan sonra ≤ %35 kelime | Deneme | Önceki 38 V2/V3 senaryosunda metnin ortanca %49'u cevaptan sonra geliyordu |
| ≤ 65 kelime (~25 sn) | Deneme | Kalanlar arasında 25 sn'lik Short %92, 46 sn'lik %51 izlendi (2 Short); YouTube "ideal süre yok" diyor |
| `mechanism` yazılı, 3+ Short'ta en az 2 farklı | Deneme | Mekanizma şimdiye kadar yazılmıyordu; hangisinin tuttuğu ölçülemiyordu |

**Deneme kuralları kanıt değildir.** 19 Ocak 2027'de 4 haftalık karar raporuyla birlikte değerlendirilir: kuralla
üretilen en az 5 Short akışa girmiş (≥ 30 izlenme) olmalı ve ortanca etkin izlemeleri (kalma × izleme, izleme en çok
%100) 22–26 Aralık üretimininkinden en az 5 puan yüksekse kalır, düşükse silinir; arada kalırsa iki hafta daha denenir.
Tarih geçince kapı hatırlatır.

"Sonuç önce" kanca kuralı 28 Aralık'ta Short'lar için değişti (§11).

## 11. Short açılışı (28 Aralık 2026 kare kare inceleme)

Yayındaki 17 Short'un ilk kareleri, izlenme eğrileri ve kalma oranları karşılaştırıldı.

| Bulgu | Sayı | Güven | Üretimdeki karşılığı |
|---|---|---|---|
| Video boş kareyle açılıyor | 17 Short'un 13'ü. Kalma: uzun boşluk %23, 1–3 boş kare %41, dolu kare %55 | Kusur kesin; etkinin büyüklüğü değil (8 ölçülebilir Short, ülke dağılımı da farklı) | `hook_line`: soru, rakam ve altyazı ilk karede. **Kapıyı durdurur** |
| İlk cümle cevabı verince ikinci kayıp | 8 Short'un 6'sında 4–7. sn; 3. sn'de izleyenlerin ortanca %62'si 8. sn'de kalıyor | Orta (aynı yer, 6/8) | İlk `payoff` metnin ≥ %50'sinden sonra; soru o ana kadar üstte. Deneme, uyarır |
| Kapanış kartında kayıp | Son 3 sn'de ortanca %84 kalıyor; Kore ve şehir Short'unda %25 | Zayıf–orta | Kapanış sorusu son grafiğin üstünde, ayrı kart yok. Deneme |
| Yayın saati | 02:00 ortanca 26, 14:00 ortanca 42; aralıklar iç içe | Sonuç yok | Değişmedi |
| Hiç akışa girmeyen 5 Short (≤ 5 izlenme) | Boş kare, saat, süre, konu, kodlama ve ses düzeyi akışa girenlerle aynı | Ortak neden bulunamadı | Yok |

**Senaryoda:** her Short'a `hook_line: ["COAL VS SUN:", "WHO LEADS IN EUROPE?"]` yazılır: 1–2 satır, satır ≤ 26 harf,
rakamsız, soru işaretiyle biter. İlk cümlede yine doğrulanmış bir rakam olur ama bu, sorunun cevabı değildir. Cevap
`role: payoff` bölümündedir. Başlık cevabı ele veriyorsa başlık da soruya çevrilir.

**Render (`hat/v2/render.py`):** `hook_line` olan Short'ta ilk sahne kendi animasyonunun 0,6. saniyesinden başlar; soru
bandı cevaba kadar kalır; `close` bölümü kart yerine önceki grafiğin üstüne yazılır; son boşluk 0,35 sn. Alanı olmayan eski
projeler aynı görüntüyü üretir.

**Ölçü:** hangi Short'ta hangi değişiklik olduğu `data/deney/short-degisiklikleri.yaml`'da. Her değişikliğin ölçüsü ayrıdır:
kalma (A), 8. sn / 3. sn (B), son 3 sn (C), 48 saatlik izlenme (D). Haftalık `tutma.md` B ve C'yi yazar.

**Süren denemelere etkisi:** 8 Ocak güneş–sağlık karşılaştırmasının iki tarafı da aynı değişikliği aldığı için geçerli
kalır; önceki paketlerle karşılaştırma yapılırken A–C hatırlanır. "Tahmin et" Short'u (PR #39) yayına hazır haliyle
duruyor, dokunulmadı; onun 3 Ocak sonucu B'nin ilk bağımsız işaretidir. Sonuç olumsuzsa B kuralı 19 Ocak beklenmeden
gözden geçirilir. B'yi o sonuç gelmeden uygulama nedeni, eğrilerdeki 4–7. saniye kaybının zaten yayındaki 8 Short'un
6'sında görülmesidir.

## Ek: başlık ve küçük resim varyantları (V2 yol haritası)

Senaryoya `title_options` ile en az 3 başlık yazılır; isteğe bağlı `thumbnail_variants: [{pattern, beat | visual, t, overlay}]` ile
B ve C küçük resimleri elle seçilebilir (yoksa `python -m hat varyant` uzun videonun farklı türdeki sahnelerinden kendisi seçer).
Varyantlar birbirinden ve önceki küçük resimlerden dHash ile en az 12 bit farklıdır.

## Ek: çok dilli altyazı ve meta (V5 yol haritası)

Çeviri `projects/<id>/translations/<dil>.yaml` dosyasına üretim oturumu tarafından yazılır (harici çeviri API'si yok).
Her bölümdeki rakamlar İngilizceyle aynı olmalı (ondalık virgül, binlik nokta; "1" sayma sözcüğü serbest); tutmayan dil
için dosya üretilmez. Yayın aracı `<anahtar>-altyazi.<dil>.srt` dosyalarını ek altyazı olarak, `<anahtar>-yerel.json`
dosyasını `localizations` olarak yükler (yerel açıklamanın altına İngilizce açıklama, bölümler ve kaynaklarla eklenir).
Dublaj (ayrı ses kanalı) herkese açık API'de olmadığı için yapılmaz. İlk örnek: `projects/v2-earth-peak/translations/`.

## Ek: ses kalitesi (V7 yol haritası)

- Anlatım miksten önce ffmpeg zincirinden geçer: 80 Hz altı kesilir, 3 kHz'te +2 dB netlik, "s" sesleri yumuşatılır,
  hafif sıkıştırma (2,5:1). Zamanlama ölçümleri (altyazı senkronu) işlenmemiş anlatımdan yapılır. Kapatmak için
  senaryoda `voice_chain: false`.
- Müzik kısması 250 ms'de yumuşar ve anlatım sırasında müzik en az **12 dB** altta kalana kadar kendiliğinden derinleşir;
  ölçüm `render/<parça>.ses.json`'a yazılır, kalite kapısı kontrol eder.
- Yeni kodla üretilen efektler (CC0): `pop` (sıralama çubuğu, varsayılan), `count` (sayaç, varsayılan), `chime`,
  `swell` (senaryoda `visual.sfx` ile).
- Gerçek ölçüm (v2-korea Short, 20 Aralık 2026): −14,2 LUFS, anlatım sırasında müzik 13,2 dB altta.


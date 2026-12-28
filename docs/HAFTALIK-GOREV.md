# Video üretimi (salı ve cuma 18:47, İstanbul)

Zamanlanmış görev **Format V3** ile her çalışmada 1 uzun video + Short paketi üretir. Paket boyu ve yuvalar
`docs/URETIM-PLANI-2027-01.md`'dedir (13 Ocak 2027'den itibaren günde 3 Short: 02:00, 14:00, 20:00 TR). Kurallar:
`docs/FORMAT-V3.md` (V3'ün eklediği ve değiştirdiği), `docs/FORMAT-V2.md` (görsel dil, ses, kanca, dürüstlük). Dal: `main`.

Öncelik **uzun video**: para kazanma eşiği uzun video izlenme saatiyle dolar, Short'lar uzun videoya izleyici getirir.

## Adımlar

```
git clone https://github.com/iwillcodesomething/veri-hikayeleri && cd veri-hikayeleri
python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
python -m hat model                 # Kokoro ses modeli (~350 MB)
python -m hat takvim                # V22: önümüzdeki 14 gün: boş Short yuvaları, çakışma, aynı konudan seri
                                    # (yuva seçimini ve konu çeşitliliğini buna göre yap; salt okunur)
                                    # V23: paket hazırken `python -m hat takvim --oner <Short sayısı> --aile <aile>`
                                    # yayın onayı mesajındaki takvim önerisini verir
python -m hat onkontrol uretim --beceriler   # V13: GitHub oturumu, dal, model, disk, ffmpeg. HATA varsa üretime
                                    # başlama; çıktıdaki tek satırlık çözümü uygula ya da durumu sohbete yaz.
export HAT_OZGUNLUK=/mnt/project-files/youtube/ozgunluk-kaydi.json   # önceki tüm videoların parmak izi (ortak klasör)
test -f "$HAT_OZGUNLUK" || cp data/ozgunluk-kaydi.json "$HAT_OZGUNLUK"
python -m hat beceriler             # gizli iwillcodesomething/mizah-duygu (main) → .beceriler/ (git'e girmez).
                                    # Oturumda depo bağlı değilse önce ekle; alınamazsa uyarı verir, üretim devam eder.

# 0. Önce günlük ölçümü oku: git fetch -q origin olcumler && git show origin/olcumler:ozet.md
#    (son 7 gün / 1.000 hedefi, tutan ve tutmayan Short'lar, konu ortancaları; docs/OLCUM-VE-KONU-SECIMI.md "Günlük ölçüm").
#    Hazır paket yoksa konu ve sıra seçiminde bu sayılar radardan ve becerilerden önce gelir.
#    Sonra izlenme raporunu oku: raporlar dalında son.md (en üstte 8.000 saat ilerlemesi; 1 Şubat 2027 eşiği); kurallar docs/OLCUM-VE-KONU-SECIMI.md
#    + raporlar dalında tutma-kurallari.md (V1, izlenme eğrisinden çıkan kurallar): senaryoyu bu kurallara göre yaz;
#      dosya yoksa ya da "Henüz eğri verisi yok" diyorsa FORMAT-V3 yeter.
export HAT_RADAR_DURUM=/mnt/project-files/youtube/radar-durum.json   # V3: veri deposu durumunun ortak kopyası
git fetch -q origin raporlar && git worktree add -q /tmp/raporlar origin/raporlar   # V21: haftalık raporlar
python -m hat radar --rapor /tmp/raporlar   # V3 + V21: build/radar.md — yaklaşan yayın/gün, değişen veri deposu,
                                    # aile ağırlığı × kanalın kendi aile performansı (en az 3 olgun video olan ailelerde)
# 1. Konuyu radar.md'nin ilk sırasından seç (gerekçe tabloda). Radarın önerdiği yeni aday KONULAR.md'de yoksa ekle.
#    Radar yoksa: docs/KONULAR.md'den sıradaki konuyu seç (yapılanlar: v2-korea, v2-earth-peak). Satırdaki kanca türü / küçük resim
#    kalıbı / temayı kullan; rapor bir aileyi öne çıkarıyorsa o aileden sıradakini al.
#    Veri "eklenecek" ise önce data/sources.yaml'a ekle (Systema Globalis, CC BY 4.0) ve: python -m hat veri <veri-seti>
# 2. projects/<yeni-id>/script.yaml yaz: format: v3 (şablon FORMAT-V3 §6, örnek görseller projects/v2-earth-peak).
#    Uzun video 1.500–2.100 kelime (10–14 dk), ≥ 6 bölüm, her bölüm ≤ 2,5 dk; angle.thesis + counterpoint;
#    en az 2 "Our read:" (role: take) ve 1 caveat; open_loop; son kart ≥ 8 sn; Short'lar FORMAT-V3 §10
#    ve §11 kurallarıyla: hook_line (ilk karede rakamsız soru; yoksa kapı durdurur), cevap ikinci yarıda, ≤ 65 kelime, en güçlü cevap sona yakın (role: payoff), kapanış ≤ 8 kelime, mechanism yazılı, kart
#    "Full video on our channel" / "WATCH"; "link below" yok (tıklanmıyor, kapı durdurur). voice_intro.say yaz (Ekrem için 1–2 cümle, rakamsız). Ses dosyası
#    /mnt/project-files/youtube/ses/<yeni-id>/ altında varsa voice_intro.file ile ver; yoksa video girişsiz üretilir.
#    Başlık, kanca, Short metinleri, küçük resim yazısı ve "Our read" yazılırken .claude/skills/curvelore-metin/SKILL.md
#    uygulanır (.beceriler/ altındaki viral-ortak + mizah-duygu, FORMAT-V3 §9). Becerilerden metin bu depoya kopyalanmaz.
# V17: her parça (uzun + her Short) için data/vay-puanlari.yaml'a satır ekle: YouTube başlığı, ana rakam ve karşılanan
#      ölçütler (rakam, ters, buyukluk, yakinlik, kaynak; docs/OLCUM-V14-V18.md §V17). Puan konu seçilirken yazılır,
#      sonradan değiştirilmez; dalla birlikte main'e girer.
python -m hat dogrula <yeni-id>      # her rakam veriyle eşleşmeli
python -m hat ozgunluk <yeni-id>     # V3 kuralları + önceki videolarla benzerlik; ❌ varsa senaryoyu değiştir
python -m hat viral <yeni-id> --rapor /tmp/raporlar   # viral-ortak: başlık/açıklama/etiket + satış dili (danışma, build/<id>/viral-kontrol.md);
                                     # "geliştirilebilir" satırlarını V3'ü bozmadan düzelt; beceri deposu yoksa atlar
python -m hat uret <yeni-id> --taslak   # hızlı önizleme (isteğe bağlı)
python -m hat uret <yeni-id>         # son çıktı + kalite kapısı (0 = geçti, 2 = kaldı); geçerse özgünlük kaydı güncellenir
# V5 + V11 (her videoda): projects/<yeni-id>/translations/<dil>.yaml yaz, 10 dil: es pt hi ar id fr de ja ru tr
#    (başlık ≤ 100, açıklama, her bölüm; rakamlar İngilizceyle aynı ve rakamla; her bölüm İngilizceden en fazla ~%10
#    uzun, çünkü seslendirilecek; şablon projects/v2-earth-peak/translations/). Diller birbirinden bağımsız: alt
#    ajanlara bölünebilir. Çıktılar teslim klasörüne kopyalandıktan sonra:
#    python -m hat ceviri <yeni-id> --dizin /mnt/project-files/youtube/<YYYY-MM-DD>-<konu>    # ❌ = rakam tutmuyor
#    python -m hat dublaj <yeni-id> --dizin <aynı klasör> --dil es --dil pt --dil fr --dil hi --dil de --dil ja   # hızlı diller
#    Chatterbox dilleri (ru ar tr id) GitHub Actions'ta paralel: dublaj-is/<yeni-id> dalına dublaj-is.json +
#    is/render/*.zamanlama.json (build/<id>/render/ altından) it, "Dublaj üret" işi bitince yapıtları indir
#    (gh api .../actions/runs/<id>/artifacts) ve teslim klasörüne koy. "çeviri uzun: <bölüm>" = o bölümü kısalt, tekrar.
#    Ayrıntı: docs/DUBLAJ.md. Ses kanalları Studio'dan eklenir (adımları teslimde Ekrem'e ver).
python -m hat varyant <yeni-id>      # V2: 3 başlık + 3 küçük resim (build/<id>/varyantlar/, Studio Test & Compare);
                                     # 2 = uyarı (title_options < 3 ya da farklı küçük resim çıkmadı) → senaryoya ekle
```

Süre: uzun video ~20–30 dk render (4 çekirdek), her Short ~2 dk. Ölçülen: 26 Aralık, senaryo ve çeviri hazırken 1 uzun + 8
Short 1 sa 23 dk; 22 Aralık, senaryo da yazılırken 1 uzun + 6 Short 2 sa 14 dk. Dublaj bunun dışında 5–6 saat sürer:
teslimi bekletmez, videolar bitince ayrı iş olarak sürer.

## Çıktılar (`build/<id>/`)

- `render/<id>.mp4` (uzun video, 1920×1080), `render/short-*.mp4` (1080×1920)
- `kucuk-resim.png` (1280×720), `short-*-kapak.png`
- `uzun-video.srt`, `short-*.srt`
- `uzun-video-yukleme-metni.txt`, `short-*-yukleme-metni.txt` (başlık, açıklama + "Our take", bölümler, kaynaklar, etiketler)
- `kalite-kapisi.md`, `onizleme-kareler.jpg`
- `viral-kontrol.md` (danışma; teslim dosyalarına girmez)
- `topluluk.md` (V6: `python -m hat topluluk <id>`; yarın gönderisi, anket + cevap, sabit yorum; teslime girer, Ekrem Studio'da yapıştırır)
- `varyantlar/kucuk-resim-A|B|C.png`, `basliklar.txt`, `TEST-COMPARE.md` (V2; teslime girer: Ekrem Studio'da Test & Compare açar)

## V9: ek Short'lar ve haftalık plan

Teslim klasörü hazır olunca (uzun video + İngilizce SRT oradayken):

```
python -m hat kes <yeni-id> --dizin /mnt/project-files/youtube/<YYYY-MM-DD>-<konu> --zaman <uzun videonun yayın zamanı>
```

Uzun videodan rakamla/soruyla açılan 5–6 parça (25–55 sn) 1080×1920'ye kesilir (`short-k<n>-…`), aynı klasöre
`haftalik-plan.md` yazılır (uzun video önce, Short'lar günde bir, TR 02:00). Plan ve dosyalar Ekrem'e verilir; zamanlama
yalnız onun "yayınla" onayından sonra planın içindeki tek komutla yapılır. 2 = 5'ten az parça çıktı (senaryoda rakamlı
bölüm açılışı az).

## Teslim

Dosyaları `/mnt/project-files/youtube/<YYYY-MM-DD>-<konu>/` altına kopyala, ~10 sn sonra var olduklarını kontrol et;
kanala dosyaları ek olarak, başlık/açıklama/etiketleri kopyalanabilir kod bloklarında ver. Para/sağlık konusuysa ve ses
dosyası yoksa Ekrem'e okuyacağı `voice_intro.say` cümlesini de ver (isterse kaydedip gönderir, bir sonraki üretimde
girer; zorunlu değil).

Yayın aracı:

```
python -m hat yayinla /mnt/project-files/youtube/<YYYY-MM-DD>-<konu> --zaman <ilk yayın, TR saati>   # deneme
python -m hat paket-gonder /mnt/project-files/youtube/<YYYY-MM-DD>-<konu>                           # paket/<ad> dalı
```

**Takvim:** Short'lar `python -m hat takvim --oner <sayı>` ile sıradaki boş yuvalara dağıtılır, aynı konudan art arda en çok 3;
uzun video kendi Short'larından önce, 03:00'te çıkar. Takvim yayın onayı mesajında dosyalarla birlikte sorulur. Yükleme yalnız onun "yayınla" onayından sonra,
sohbetteki oturum tarafından başlatılır (`.claude/skills/kanal-yonetimi/SKILL.md`). Zamanlanmış görev kendisi yükleme
başlatmaz; hesap girişi ve para harcama yok.

## Kalite kapısı kalırsa

Yayına önerme. `kalite-kapisi.md`'deki ❌ satırını düzelt ve yeniden üret. Sık görülenler:
- **Süre 9 dk'nın altında:** bölüm ekle (yeni bir karşılaştırma ya da "take"); cümle şişirerek doldurma.
- **Bölüm 2,5 dk'yı geçiyor:** bölümü ikiye ayır, ikinci yarıyı rakam ya da soruyla aç.
- **Başlık / küçük resim kalıbı ya da tema önceki videoyla aynı:** KONULAR'daki dağılıma bak, başka kalıp seç.
- **Metin örtüşmesi / açılış aynı:** kalıp cümleleri yeniden yaz, açılışı bu konunun rakamıyla kur.
- **Rakam kaynaksız:** iddia ekle ya da cümleden çıkar.

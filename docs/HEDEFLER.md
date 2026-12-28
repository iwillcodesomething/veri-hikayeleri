# Hedef tablosu

Bu dosya `data/deney/hedefler.json`'dan üretilir: `python -m hat hedefler`. Elle düzenlenmez.

**Ana hedef: son 7 günde en az 1.000 yeni izlenme.** Düşürülmez. Ara hedefler ona giden basamaklardır ve gerekçesi yazılarak
yenilenebilir. Tahminlerin hepsi az örneğe dayanır (21 Aralık'tan beri 12 Short) ve ölçüldükçe düzeltilir.

## Hesap: kabul edilen adımlar nereye çıkarır

| Adım | Haftalık toplam | Katkı | Dayanak |
|---|---:|---:|---|
| Son haftanın 11 yeni Short'u | 397 |  | Sayaç, 28.12 20:40. Aynı haftada eski videolar 59 daha getirdi; bu kısım kalıcı sayılmadı. |
| Haftada 14 Short (günde 2, boş yuva yok) | 509 | +112 | 21 Aralık'tan beri çıkan 12 Short'un ortalaması 36,3 izlenme × 14. Aralık: 0 ile 250. |
| Konu: nüfus yerine güneş ve şehir | 600 | +91 | Konu ortalaması az örnekle geldiği için genel ortalamaya çekildi (4 Short'luk ağırlık): güneş 59, nüfus 31, sağlık 27. 3–12 Ocak karışımı Short başına 42,9. Aralık: 0 ile 275. |
| Yeni açılış: kalma %47'den %55'e | 651 | +51 | Varsayım: kalma artışının yarısı izlenmeye geçer. Kendi verimiz bunu göstermiyor (8 Short'ta kalma ile izlenme ters yönde). Aralık: 0 ile 102. |
| Diğer adımlar (bağlantı, yorum, dublaj, uzun video) | 655 | +4 | Şu ana kadarki toplam katkıları sıfıra yakın; ölçülür ama hesaba güvenilmez. |
| 8 Ocak'ta güneş tutarsa: Short'ların yarısı güneş ve enerji | 704 | +49 | A2 kuralına bağlı. Güneş tutmazsa bu satır ve konu satırının çoğu düşer; üçüncü Short'la beklenen toplam yaklaşık 850 olur. |
| 13 Ocak'tan itibaren günde 3 Short (haftada 21) | 1054 | +350 | Short başına izlenme düşmezse 704 × 21/14, yuvarlanmış. %25 düşerse +90 ve toplam yaklaşık 790. |

**Hepsi tutarsa haftada yaklaşık 1054.** Katkılar sırayla eklendi: her adım bir öncekinin üstüne hesaplandı, aynı izlenme iki kez sayılmadı.

Onay bekleyen ek adım:

| | Ek adım | Beklenen katkı | Onay | Karar günü |
|---|---|---|---|---|
| E3 | Akışa girmeyen beş Short'u yeni açılış ve başlıkla yeniden yayınlama | Bir defalık +180 (tahmin) | Kanal sahibinin onayı gerekir: yeni yayın; eskilerin silinmesi ayrı onay | A7 sonucundan sonra, 11 Ocak |

Son 12 Short'un dağılımıyla yapılan benzetimde bir haftanın 1.000'i geçme olasılığı %57; üçüncü Short izlenmeyi bölüp Short başına %25 düşürürse %12.

Üretim ve yuvalar: docs/URETIM-PLANI-2027-01.md.

## Haftalık basamaklar

| | Gün | Hedef | Tutmadı sınırı | Durum | Not |
|---|---|---:|---:|---|---|
| B1 | 04.01.2027 | 400 | < 300 | bekliyor | 12 Short çıkar; dokuzu yeni açılışla (altısı değiştirilen, üçü 29 Aralık paketi). Bugünkü 456'dan düşük, çünkü ilk haftanın eski videolardan gelen 59 izlenmesi ve en çok izlenen günleri hesaptan çıkıyor. |
| B2 | 11.01.2027 | 600 | < 450 | bekliyor | 14 Short'un hepsi yeni açılışla; güneş payı üçte bir. |
| B3 | 18.01.2027 | 750 | < 550 | bekliyor | Haftada 19 Short çıkar (13 Ocak'tan itibaren günde 3); ikisi planlı nüfus Short'u, son ikisi 48 saatini doldurmamış olur. |
| B4 | 25.01.2027 | 900 | < 700 | bekliyor | 21 Short'luk ilk tam hafta; ikisi planlı nüfus Short'u. Short başına izlenme %25 düşerse beklenen yaklaşık 750. |
| B5 | 01.02.2027 | 1000 | < 1000 | bekliyor | Ana hedef. Kabul edilen adımların hepsi tutarsa beklenen yaklaşık 1.050; bir haftanın geçme olasılığı %57. |

Hedef ile sınır arasında kalan hafta "tutmadı" sayılmaz; yöntem sürer, basamak bir hafta sonra yeniden ölçülür.

## Adımlar

| | Adım | Şu an (28.12.2026 20:40) | Beklenen katkı | Hedef | Gün | Tutmadı sınırı | Durum |
|---|---|---|---|---|---|---:|---|
| A1 | Haftada 14 Short (12 Ocak'a kadar) | 11 (21–28 Aralık) | +112 izlenme/hafta (tahmin, 0–250) | 14 | 11.01.2027 | < 13 | bekliyor |
| A2 | Güneş ağırlığı | Güneş ortancası 82 (4 Short), sağlık 21 (2 Short); az örnek | +91 izlenme/hafta (tahmin, 0–275) | Güneş ≥ 75 ve sağlığın ≥ 1,5 katı | 08.01.2027 | < 75 | bekliyor |
| A3 | Yeni açılış: soru ilk karede | Kalma %47 (4 Short, 251 izlenme); dolu kareyle açılan ikisinde %55 | +51 izlenme/hafta (tahmin, 0–102) | Kalma ≥ %55, en az 5 Short | 11.01.2027 | < 47 | bekliyor |
| A4 | Cevap ikinci yarıda | 3. saniyede izleyenlerin %62'si 8. saniyede kalıyor (ortanca, 8 Short) | İzlenmeye ayrı katkı yazılmadı; A3 ile birlikte etkin izlemeyi artırır | ≥ %75, en az 5 Short | 19.01.2027 | < 62 | bekliyor |
| A5 | Kısa Short, kısa kapanış | 22–26 Aralık üretiminin ortanca etkin izlemesi karşılaştırma değeridir | Ayrı katkı ölçülemez; A3 ve A4 ile aynı Short'larda | Etkin izleme ≥ 5 puan yüksek | 19.01.2027 | ≤ 0 | bekliyor |
| A6 | "Tahmin et" denemesi | 29 Aralık 02:00'de yayına giriyor | Tek Short; haftalık hesaba katılmadı | Kalma ≥ %55 ve 72 saatte ≥ 30 izlenme | 03.01.2027 | ≤ 37 | bekliyor |
| A7 | Akışa giren Short payı | %58 (21 Aralık'tan beri 12 Short'un 7'si) | Ayrı sayılmaz; kazancı A1–A3'ün içinde | ≥ %75 | 11.01.2027 | ≤ 58 | bekliyor |
| A8 | Short'tan uzun videoya bağlantı | 0 izlenme | Haftada 5'in altında; ölçülemeyecek kadar küçük | ≥ 5 izlenme/hafta | 18.01.2027 | < 1 | bekliyor |
| A9 | Sabit yorumlar | 25 Aralık'a kadar 1 yorum | İzlenmeye katkısı ölçülemez | ≥ 3 izleyici yorumu | 11.01.2027 | < 1 | bekliyor |
| A10 | On dilde dublaj ve altyazı | Dublajlı uzun video 18 saatte 0 | Ölçülemeyecek kadar küçük; izlenme olmayan videoda dil fark yaratmaz | Dublajlı videoda ≥ 10 izlenme | 04.01.2027 | < 1 | bekliyor |
| A11 | Uzun video | Son ikisi: 48 saatte 1, 18 saatte 0 | Haftada en çok 20; hesaba katılmadı | Yeni uzun videolarda ilk 48 saat ortancası ≥ 10 | 18.01.2027 | < 5 | bekliyor |
| A12 | Günde 3 Short: 02:00, 14:00, 20:00 | Günde 2. Kanal sahibi 28.12.2026'da onayladı; 13 Ocak 02:00'de başlar | +350 izlenme/hafta (tahmin); Short başına %25 düşerse +90, %33 düşerse 0 | Short başına ilk 48 saat ≥ 3–12 Ocak ortalamasının %90'ı; haftada 21 Short | 20.01.2027 | < 67 | bekliyor |

| | Nasıl ölçülür | Tutmazsa ilk bakılacak | Sonra denenecek |
|---|---|---|---|
| A1 | Günlük özet: son 7 günde yayına giren Short sayısı | Onay geç mi geldi, kuyruk çalışmadı mı, kapı mı durdurdu? | Hazır paketten iki Short'u yedek tut; onayı üretimle aynı akşam iste. |
| A2 | docs/SALI-PAKETI-2026-12-29.md kuralı: 3 güneş ve 3 sağlık Short'unun ilk 48 saati | Güneş Short'ları akışa girdi mi; girdiyse kalma mı düşük? | Konu dağılımı eskisine döner; ülke yarışması kalıbı şehir ve para konularında denenir. |
| A3 | Günlük özet: 31 Aralık'tan beri çıkan, en az 30 izlenmeli Short'ların toplu kalması (Analytics 2–3 gün geriden) | Soru mu ilgisiz, ilk rakam mı zayıf? En iyi ve en kötü ikişer Short'un ilk karesi yan yana konur. | Soru bandı yerine tek dev rakam ya da iki seçenekli kart; sıradaki pakette yarı yarıya. |
| A4 | Haftalık tutma.md; gözden geçirme FORMAT-V3 §10 ile aynı gün | Eğri hangi cümlede kırılıyor? | Kırılan yerdeki sahne kısalır; ara cevap 5. saniyeye konur. |
| A5 | FORMAT-V3 §10: akışa girmiş en az 5 Short | Süre mi, konu mu? Aynı konudaki kısa ve uzun Short karşılaştırılır. | §10'daki kural: düşükse silinir, arada kalırsa iki hafta daha. |
| A6 | DENEY.md kuralı; yayından 5 gün sonra okunur | ≤ 5 izlenme: akışa girmedi, biçim hakkında bilgi yok. | Akışa girmediyse aynı biçimle ikinci Short; %38–54 arasında bir deneme daha. |
| A7 | Günlük özet: 31 Aralık'tan beri çıkan, 48 saati dolmuş Short'larda 5'ten çok izlenenler | Neden bilinmiyor; girenle girmeyen konu, saat ve başlıkta karşılaştırılır. | Girmeyen Short'un konusu yeni başlık ve açılışla yeniden yapılır (yeni yayın: onay ister). |
| A8 | Haftalık rapor: uzun videoların trafik kaynağı | Short izlenmesi mi az, bağlantı mı görünmüyor? | Kapanış sorusu uzun videonun başlığına bağlanır. |
| A9 | Haftalık yorum listesi (raporlar/yorumlar.md) | Yorum yayından kaç saat sonra sabitlendi? | Soru tek kelimeyle cevaplanır hale getirilir. |
| A10 | 4 Ocak dublaj değerlendirmesi | Video hiç gösterildi mi? | Yeni dublaj yüklemesi durur; önce en az 50 izlenen bir videoda denenir. |
| A11 | Günlük özet: 31 Aralık'tan beri çıkan uzun videolar | Gösterim var ama tıklanmıyor mu, hiç gösterilmiyor mu? Gösterim sayısı Studio'dan okunur. | Uzun videonun konusu o haftanın en çok izlenen Short'undan seçilir. |
| A12 | Günlük özet: 13 Ocak'tan beri çıkan Short'ların ilk 48 saat ortalaması ÷ 3–12 Ocak Short'larınınki; nüfus Short'ları iki tarafta da dışarıda. %67 sınırı şuradan: Short başına üçte bir düşüş, üçüncü Short'un getirdiğinin tamamını götürür | Üç yuvanın üçü de mi düştü, yalnız 20:00 mi? Akışa giren pay mı, giren Short'un izlenmesi mi azaldı? Konu karışımı değişti mi? | Tek okuma yetmez (hiç etki olmasa da 13'e karşı 20 Short'ta %16 olasılıkla sınırın altı okunur). 20 Ocak'ta tutmazsa yalnız 20:00 zayıfsa saat 17:00'ye alınır (sırası gelen paketin onay mesajında); 27 Ocak'ta en az 25 Short ile yine < %67 ise günde ikiye dönülür ve hazır Short'lar yedek olur |

## Günü gelen hedef

1. Günlük özetteki (`olcumler:ozet.md`, "Hedefler") sinyale bakılır; örnek yetmiyorsa beklenir ve yeni gün yazılır.
2. Tuttuysa durum `tuttu` olur ve değer yazılır.
3. Tutmadıysa neden veriyle aranır, bu sırayla: yeterince Short çıktı mı (A1); akışa girdi mi (A7); ilk saniyede mi
   kaydırıldı (A3); ortada mı bırakıldı (A4); konu mu (A2). İlk bozuk halka nedendir. Bulunamazsa "neden bilinmiyor" yazılır.
4. Satırdaki yedek yöntem denenir. Ara hedef ya da yöntem değişirse durum `yenilendi` olur; eski hedef, ölçülen değer,
   neden ve yeni hedef `gecmis` listesine eklenir, eskisi silinmez.
5. Yeni yayın, silme ya da tarih değişikliği isteyen yöntem kanal sahibinin onayını bekler.

## Etkiler nasıl ayrılır

- **Ayrılabilenler:** A1 sayıyla, A2 aynı pakette güneş ve sağlık Short'larıyla (ikisi de yeni açılışlı), A3 kalmayla,
  A4 8. saniyeyle, A12 Short başına izlenmeyle ölçülür. Her birinin ölçüsü başkadır.
- **Ayrılamayanlar:** A3, A4 ve A5 aynı Short'larda birlikte var. Haftalık izlenme artarsa payları birbirinden ayrılamaz;
  yalnız kendi ölçülerinin düzelip düzelmediği söylenir.
- **Karışan etken:** 21–28 Aralık ile Ocak haftaları arasında tatil dönemi ve ülke dağılımı da değişir. Tek haftanın
  artışı tek adıma yazılmaz; iki hafta üst üste aranır.
- **Üçüncü Short'un etkisi:** 13 Ocak'tan önceki ve sonraki dönem aynı açılışı kullanır; konu karışımı değişirse aynı
  konudaki Short'lar ayrıca karşılaştırılır. 19 Ocak değerlendirmesi (A4, A5) yayın sayısından etkilenmez: kalma ve
  izleme yüzdesine bakar.
- "Tahmin et" (A6) tek Short'tur; sonucu yön gösterir, kanıt değildir.

## Geçmiş

- 28.12.2026 E1 → A12: öneri: günde 3 Short, onay bekliyor → kabul edilmiş adım, 13 Ocak'tan itibaren. Ölçülen: yok. Neden: Kanal sahibi onayladı. Paket yayın onayları ayrıca sorulur.
- 28.12.2026 E2: öneri → hesapta koşullu satır. Ölçülen: yok. Neden: Zaten A2 kuralının sonucu; 8 Ocak'ta karar verilir.
- 28.12.2026 B3: 650, sınır 480 → 750, sınır 550. Ölçülen: günü gelmedi. Neden: O hafta 14 yerine 19 Short çıkacak. Artış, Short başına düşüşsüz +225 ile %25 düşüşlü +10 arasının ortası.

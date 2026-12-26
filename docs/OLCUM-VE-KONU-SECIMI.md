# Ölçüm ve konu seçimi

Haftalık rapor (`raporlar` dalında `son.md`, her pazartesi 08:00 TR) bir sonraki konunun, başlığın ve kancanın
seçiminde kullanılır. Haftalık üretim görevi konu seçmeden önce bu dosyayı okur.

## Hangi sayı neyi söyler

| Sayı | Nereden | Ne için |
|---|---|---|
| **Kalma (Short)** | API (engagedViews / views) | Açılış: hemen kaydırmayanların payı. İlk bakılan sayı. %60 altı: önce açılış düzelir. |
| Ortalama izleme yüzdesi (Short) | API | **Yalnız kalanların** ne kadar izlediği; hedef ≥ %70. %100 üstü döngüdür, tek ekranla şişebilir, %100'de kesilir. |
| Etkin izleme (Short) | kalma × izleme (≤ %100) | Bir gösterimin ortalama ne kadarını izlettiği; iki Short bununla karşılaştırılır. |
| İlk 3 sn tutma (Short) | API (audienceWatchRatio) | Açılışı **ölçmez**: eğri kaydıranları içermez (kalması %16 olan Short'ta 3. sn %100). |
| İlk 30 sn tutma (uzun) | API | Uzun videonun Short kancasıyla açılışı işe yarıyor mu. |
| Ortalama izleme yüzdesi (uzun) | API | Hedef ≥ %40. Düşükse bölümler kısalır, yeniden kanca sıklaşır. |
| Abone + | API | Hangi konu kanala insan bağlıyor; konu ailesi seçiminde ağırlığı en yüksek sayı. |
| Gösterim, tıklanma oranı (CTR) | **Yalnız Studio** | Başlık ve küçük resim. API vermiyor; Ekrem isterse ayda bir Studio ekran görüntüsü yeter. |
| "Kaydırmak yerine izleyenler" | **Yalnız Studio** | Short'un akışta durdurma gücü. API vermiyor; kalma en yakın vekilidir. |

## Karar kuralları

0. **Format V3 (para kazanma):** Raporun başındaki "Para kazanma eşiği" bölümü uzun video izlenme saatini (son 12 ay,
   tahmini) ve aboneyi gösterir. Konu ailesi seçiminde en büyük ağırlık **uzun videonun ortalama izleme süresi**ndedir;
   Short'lar abone ve uzun videoya trafik için ölçülür (Short izlenmesi 4.000 saate sayılmaz).

1. **Konu ailesi:** Son 4 haftada en çok abone getiren ve ortalama izlemesi en yüksek konu ailesi (nüfus, enerji,
   şehirler, ekonomi, ömür…) sıradaki iki konudan birine öncelik alır. Hiçbir aile öne çıkmazsa `docs/KONULAR.md` sırası.
2. **Short kanca testi (FORMAT-V2 §9):** İlk Short yayınlandıktan 24–48 saat sonra ortalama izleme ≥ %70 ise uzun video
   planlandığı gibi çıkar; %50'nin altındaysa uzun videonun başlığı ve ilk 30 saniyesi başka kancayla yeniden yazılır.
3. **Başlık:** En iyi tutan Short'un başlık kalıbı (sayı önde mi, soru mu, "Until now" gibi dönüş mü) bir sonraki
   videonun yedek başlıklarından birine uygulanır.
4. **Uzunluk:** Uzun videolarda ortalama izleme süresi 3 dk'nın altında kalıyorsa sonraki video 8 dk sınırında tutulur,
   bölüm sayısı azaltılır.
5. **Az veri uyarısı:** Bir videonun dönem izlenmesi 100'ün altındaysa yüzdeler karar için kullanılmaz; yalnız not edilir.

6. **Short'lar kalma ve etkin izlemeyle karşılaştırılır** (27.12.2026). %60 eşiği bizim ölçümüz değil, dış bir
   çalışmadan alınan yön işaretidir: 5.400 Short'ta "izlemeyi seçenler" %60'ın altındaysa Short nadiren büyüdü
   ([Galloway, 2023](https://threadreaderapp.com/thread/1646898356419981315.html)); o sayı Studio'nundur, kalma ile
   birebir aynı değildir. 30 izlenmenin altında kalma okunmaz.
7. **İzleyicinin ülkesi karıştırıcıdır.** İlk pilotların izlenmesinin önemli bir kısmı Türkiye'den geldi (kalma %19),
   sonrakiler ABD'den (kalma %50). Pilot–V2 farkı bu yüzden biçimin kanıtı sayılmaz.

## Sınırlar

- Analytics verisi 2–3 gün gecikmeli; rapor son iki günü dışarıda bırakır.
- Yeni kanalda ilk haftalarda sayılar küçük ve oynak; kurallar en az 3 haftalık veriyle güçlenir.

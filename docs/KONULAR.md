# Konular — Format V3 (para kazanma odaklı, 12 konu)

Ölçüt (FORMAT-V3 §5): reklam geliri yüksek aileler önde (**health, money, work, tech**), izleyiciye dokunan soru, uzun
videoyu 10–14 dk taşıyacak derinlik, her iddia açık veriden. Bireysel finans/sağlık tavsiyesi, siyasi taraf, korku için
konu yok. Eski listeler: `KONULAR-V2.md`, `KONULAR-V1.md`.

**Veri durumu:** ✓ = veri depoda; **eklenecek** = Gapminder Systema Globalis (CC BY 4.0, GitHub `open-numbers`
kopyası; depodaki `gapminder_urban` ile aynı kaynak) üretime alınırken `data/sources.yaml`'a eklenir. Tablodaki rakamlar
20 Aralık 2026'da bu kaynaklardan hesaplandı (BM üyesi ülkeler); senaryoda `claims` ile yeniden doğrulanır.

Kanca türü, küçük resim kalıbı, tema ve başlık kalıbı art arda iki videoda aynı olmayacak şekilde önceden dağıtıldı
(kapı da kontrol eder). Yayındaki 3 uzun videonun başlık kalıbı "düz cümle" ve küçük resmi "chart" olduğu için ilk
konular farklı kalıpla açılır.

| # | Aile | Başlık (çalışma adı) | Kanca (ilk 3 sn) | Rakam (kaynak, yıl) | Veri durumu | Kanca / küçük resim / tema |
|---|---|---|---|---|---|---|
| 1 | health + money | **45 Countries Outlive America While Spending Less** | İki çubuk: `$12,434 → 77.6 yrs` vs `$3,889 → 84.2 yrs` | Kişi başı sağlık harcaması 2022: ABD 12.434 $ (190 ülke içinde en yüksek); ABD'den uzun yaşayan 45 ülkenin 45'i de daha az harcıyor; Japonya 3.889 $, 84,2 yıl (ABD 77,6) | harcama eklenecek; yaşam beklentisi ✓ | versus / versus / murekkep |
| 2 | work + money | **The Countries That Work the Least Produce the Most** (5.1.2027 paketi: `projects/v3-work-hours`) | İki çubuk: `30.4 h → $89.5/h` vs `45.8 h → $9.8/h` | Haftalık çalışma saati ve saat başı GSYH 2023 (ILOSTAT via Gapminder, 83 ülke): Hollanda 30,4 sa / 89,5 $, Hindistan 45,8 sa / 9,8 $; 36 saatin altındaki 19 ülkeden 17'si saatte 50 $'ın üstünde, 40+ saat çalışan 34 ülkeden 1'i; Kore 2000→2024 −12,8 saat | ✓ (yeni: gapminder_work, sütunlar hours, gdp_hour) | versus / versus / murekkep (önceki uzun video gunes) |
| 3 | tech | **The Internet: 1% to 95% in One Lifetime** (1.1.2027 paketi: `projects/v3-internet`) | Önce/sonra: `0.8% → 94.7%` | İnternet kullanıcıları (nüfusun %'si; ITU/Dünya Bankası, Gapminder): ABD 1990 %0,8 → 2024 %94,7; 147 ülkede nüfus ağırlıklı 1995 %0,8 → 2024 %72,7; hâlâ çevrimdışı 2,15 milyar; Irak 2010→2024 +79,0 puan (en büyük artış) | ✓ (yeni: gapminder_digital, sütunlar internet, phones) | timeline / before_after / gunes (önceki uzun video grafit) |
| 4 | money | **You'd Be 16 Times Poorer in 1800** (26.12.2026 paketi: `projects/v3-money-1800`) | `16x` dev rakam, 1800 ile bugün yan yana | Kişi başı gelir (GDP per capita, PPP, 2021 sabit $; Gapminder v32) 1800 → 2023: dünya 1.181 $ → 19.107 $ (×16,2); en zengin/en yoksul farkı 13,5 → 156 kat; 157 ülkeden 7'si iki katına bile çıkmadı | ✓ (gapminder_fasttrack, sütun gdp) | you / big_number / bordo |
| 5 | health | **How Long Would You Live If Born Elsewhere?** (29.12.2026 paketi: `projects/v3-born-elsewhere`) | Aynı bebek, iki ülke: `55 vs 85 years` | Yaşam beklentisi 2023: Orta Afrika Cumh. 55,0, Singapur 85,4 | ✓ | map / map / grafit (önceki uzun video bordo, ondan önceki murekkep) |
| 6 | tech | **More Phones Than People: Where It Happened First** | Kişi ızgarası, her kişiye 1, sonra 2 telefon düşer | 100 kişiye mobil abonelik 2024: BAE 203, G. Kore 172,5, ABD 113 | eklenecek | countdown / rank / grafit |
| 7 | energy + tech | **The Country That Went Solar Overnight** | Elektrik payı çubuğu birkaç yılda fırlar | Ember via OWID (Pilot 1'in Pakistan bulgusu aday; Pilot 1 ile metin örtüşmesi kapıda ölçülür) | ✓ | timeline / before_after / gunes |
| 8 | money | **1,097% in One Year: Where Prices Ran Away** | Market fişi uzar: `+1,097%` | Yıllık enflasyon 2024: Zimbabve %1.097, Sudan %244, Arjantin %208, ABD %2,5 | eklenecek (siyasete yakın: suçlama yok, yalnız veri ve "neden genelde para basımıyla birlikte görülür" açıklaması kaynakla) | number / big_number / bordo |
| 9 | health | **Which Countries Quit Smoking Fastest?** | Kişi ızgarasında sigara içenler söner | Yetişkin sigara içme oranı (Systema Globalis, 2000–); veride 2030'a kadar projeksiyon var, yalnız gözlenen yıllar kullanılacak | eklenecek | versus / chart / murekkep |
| 10 | money + population | **Where Grandparents Outnumber Kids** | İki çubuk yer değiştirir: 0–14 vs 60+ | BM yaş grupları via Gapminder; emeklilik ve iş gücü bağlantısı yalnız veriyle | eklenecek | question / versus / grafit |
| 11 | money | **Where Your Salary Makes You Rich** | `$30 a day = richer than X% of the world` | Gapminder gelir dağılımı (satın alma gücüyle); tavsiye değil karşılaştırma | eklenecek | you / big_number / gunes |
| 12 | population | **99 of 195 Countries Stopped Replacing Themselves** | Harita yarısı kırmızıya döner: `99 of 195` | 2023'te 195 BM üyesinin 99'u doğurganlıkta 2,1'in altında | ✓ | map / map / bordo |

Sıra: tablo sırası (aynı aile art arda iki kez gelmez). Haftalık rapor bir aileyi öne çıkarırsa
(`docs/OLCUM-VE-KONU-SECIMI.md`, V3'te ağırlık uzun videonun ortalama izleme süresinde) o aileden sıradaki konu öne alınır.

Notlar:
- 1. konu bir sağlık sistemi tartışması değil: "daha çok harcamak daha uzun yaşamayı getirmiyor" verisini gösterir,
  politika önerisi yapmaz; çekince: yaşam beklentisini sağlık harcaması dışında birçok etken belirler.
- 2. konuda yıllar farklı (saat 2019, üretim 2025); senaryoda iki seri aynı yıla eşlenmeden karşılaştırma yapılmaz.
- Rakamlar yuvarlanmış ve tek kaynaktan; üretimde `python -m hat dogrula` ile yeniden hesaplanır.

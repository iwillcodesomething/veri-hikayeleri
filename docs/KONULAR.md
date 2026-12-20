# Konular — Format V2 (12 konu)

Ölçüt: izleyiciye dokunan, gerilimli bir soru; başlıktaki her iddia veriden çıkıyor. Siyaset, savaş, finansal tavsiye yok. Eski liste: `KONULAR-V1.md`.

"Veri durumu" sütunu: **✓ hesaplandı** = rakam bu depodaki kesitten bugün hesaplandı; **eklenecek** = veri seti açık lisanslı ve GitHub'da mevcut, üretime alınırken `sources.yaml`'a eklenir.

| # | Başlık (çalışma adı) | Kanca (ilk 3 sn) | Veri | Veri durumu |
|---|---|---|---|---|
| 1 | **South Korea Is Disappearing** (deneme Short) | `100 → 13 grandchildren` | UN WPP 2024 via Gapminder: doğurganlık, nüfus | ✓ 0,72 çocuk; 51,7M → 21,8M (−%58, 2100) |
| 2 | **The Day Earth Stops Growing** | Dünya nüfus sayacı durur: `10.29 billion — 2084` | UN WPP 2024 via Gapminder (dünya nüfusu) | ✓ zirve 2084, 10,29 milyar (bugün 8,16) |
| 3 | **How Long You'd Live If Born Elsewhere** | Aynı bebek, iki ülke: `55 vs 85 years` | Gapminder yaşam beklentisi | ✓ 2023: Orta Afrika Cumh. 55,0 – Singapur 85,4 |
| 4 | **Half the World Stopped Replacing Itself** | Dünya haritası yarısı kırmızıya döner: `99 of 195` | UN WPP 2024 via Gapminder: doğurganlık | ✓ 2023'te 195 BM üyesinin 99'u 2,1'in altında |
| 5 | **The Island Losing 62% of Its People** | `−62%` ve kişi ızgarası söner | UN WPP 2024 via Gapminder: nüfus projeksiyonu | ✓ Jamaika 2024→2100 −%62 (BM orta senaryo) |
| 6 | **These Countries Will Be 4× Bigger by 2100** | Haritada 4 ülke şişer: `×4` | UN WPP 2024 via Gapminder | ✓ Angola +%296, KDC +%294, Tanzanya +%283, Somali +%254 |
| 7 | **The Countries Running Out of Water** | Su bardağı boşalır: kullanılan su > yenilenen su | Dünya Bankası WDI via Gapminder: su çekimi ve yenilenebilir su (kişi başı) | eklenecek (kapsam ve yıl kontrol edilecek; "running out" yalnız çekim/yenilenen > %100 olan ülkeler için) |
| 8 | **Where Your Salary Makes You Rich** | `$30 a day = richer than X% of the world` | Gapminder medyan gelir (mincpcap_cppp) ve gelir dağılımı | eklenecek (tavsiye değil, karşılaştırma; satın alma gücü paritesiyle) |
| 9 | **The Countries Where Grandparents Outnumber Kids** | İki çubuk yer değiştirir: 0–14 yaş vs 60+ | UN WPP via Gapminder yaş grupları | eklenecek (yaş grubu dosyaları Gapminder'da mevcut) |
| 10 | **In 1800, Half of All Children Died** | Kişi ızgarası: 100 bebekten kaçı 5 yaşını görür | Gapminder çocuk ölümleri (child_mortality_0_5) | eklenecek ("half" ancak veri ≥ %50 gösterirse; değilse başlık rakama göre değişir) |
| 11 | **If Everyone Lived Like Bangladesh** | Dünya nüfusu tek bir ülkenin yoğunluğuna sığar | Dünya Bankası WDI via Gapminder: nüfus yoğunluğu | eklenecek |
| 12 | **The Country That Went Solar Overnight** | Elektrik payı çubuğu birkaç yılda fırlar | Ember via OWID energy | ✓ veri depoda; ülke seçimi üretimde kesinleşecek (Pilot 1'in Pakistan bulgusu aday) |

Sıra önerisi (aynı tema art arda gelmesin): 1 → 3 → 12 → 2 → 8 → 5 → 10 → 7 → 4 → 11 → 9 → 6.

Notlar:
- 5. konuda Ukrayna (−%60) bilerek seçilmedi: düşüşte savaş etkisi var, siyasete girer.
- "Disappearing / running out / collapse" gibi güçlü fiiller yalnız `title_basis` ile desteklenirse kullanılır (bkz. FORMAT-V2 §7).

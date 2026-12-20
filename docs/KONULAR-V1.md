# İlk 12 konu

Her konu yeni bir soru ve kendi veri analizimizle başlar; anlatı yapısı videodan videoya değişir (özgün olmayan içerik kuralına karşı). Tüm veri setleri bu oturumdan erişilebilen açık lisanslı kaynaklardan seçildi: Our World in Data'nın GitHub depoları (CC BY 4.0) ve Gapminder Systema Globalis (CC BY 4.0).

Sıra, aynı temanın art arda gelmemesi için karıştırıldı.

| # | Başlık (çalışma adı) | Soru | Veri seti | Neden ilgi çeker | Anlatı yapısı |
|---|---|---|---|---|---|
| 1 | Solar Just Passed Wind. Nuclear Is Next. (**Pilot 1**) | Güneş rüzgârı nasıl geçti, sırada kim var? | OWID energy (Ember) | 2025'te ilk kez yaşanan bir dönüm noktası; Pakistan sürprizi | Yarış |
| 2 | The Year Humanity Became Urban (**Pilot 2**) | İnsanlık ne zaman çoğunlukla kentli oldu? | Gapminder / Dünya Bankası WDI | 2007 dönüm noktası + "kırsal da rekor kırdı" bilmecesi | Dönüm noktası + istisnalar |
| 3 | The Women-Men Life Gap | Kadınlar her ülkede erkeklerden uzun mu yaşıyor; fark nerede en büyük? | Gapminder: life_expectancy_female / male | Herkesin merak ettiği, evrensel bir soru; ülkeler arası şaşırtıcı uçlar | Bilmece → ipuçları → cevap |
| 4 | Countries Running on Rivers | Elektriğinin çoğunu hidroelektrikten alan ülkeler hangileri? | OWID energy | Norveç, Paraguay gibi beklenmedik liderler; kuraklık yıllarının izi | Harita gezisi (ülke ülke) |
| 5 | The World's Fastest-Growing Populations | Nüfusu en hızlı büyüyen ülkeler hangileri ve bu ne kadar sürecek? | Gapminder: population_growth_annual_percent, total_population_with_projections | İzleyicinin varsayımlarını sınar (Afrika, Körfez) | Önce/sonra karşılaştırması |
| 6 | Who Already Passed Peak Coal? | Kömür elektriği hangi ülkelerde zirveyi gördü, hangilerinde hâlâ artıyor? | OWID energy | Pay düşerken toplamın artması (Pilot 1'deki ayrımın derinleşmesi) | İki grup karşılaştırması |
| 7 | The Most Crowded Countries on Earth | Kilometrekareye en çok insan düşen ülkeler hangileri? | Gapminder: population_density_per_square_km | Singapur, Bangladeş gibi uçlar; ölçek hissi veren görseller | Ölçek gezisi (küçükten büyüğe) |
| 8 | France and the Nuclear Exception | Elektriğinde nükleere en çok dayanan ülkeler ve nükleerin küresel payı neden düştü? | OWID energy | Pilot 1'in "sıradaki nükleer" sorusunun devamı | Tarihsel zaman çizelgesi |
| 9 | How Smoking Fell Out of Fashion | Yetişkinlerde sigara içme oranı nerede, ne kadar düştü? | Gapminder: smoking_adults_percent_of_population_over_age_15 | Olumlu bir değişim hikâyesi; ülkeler arası büyük farklar (tavsiye değil, veri) | Kazananlar/geride kalanlar |
| 10 | Whose Emissions Have Already Peaked? | Kişi başı CO₂ hangi ülkelerde zirveyi geçti? | OWID co2-data (GitHub) | Tartışmalı konuda siyaset yapmadan, yalnızca veriyle | Dönüm noktası avı |
| 11 | The Birth Rate Turn | Dünyada 1.000 kişi başına doğum sayısı nasıl ve nerede düştü? | Gapminder: crude_birth_rate_births_per_1000_population | Pilot 2'deki nüfus artışının "neden"ine bağlanır | Soru-cevap zinciri |
| 12 | Wind's Quiet Champions | Elektriğinin en büyük kısmını rüzgârdan alan ülkeler hangileri? | OWID energy | Danimarka, İrlanda, Uruguay; Pilot 1'in rüzgâr tarafı | Sıralama + sürpriz |

Notlar:
- 3, 5, 7, 9 ve 11 için kullanılacak Gapminder dosyaları `data/sources.yaml`'a eklenmedi; konu üretime alınırken eklenir ve lisans/kaynak kaydı o anda yapılır.
- 10 için OWID co2-data indirildi ve CC BY 4.0 lisanslı; üretime alınırken kaynaklara eklenecek.
- Konu 9 sağlık verisi kullanır ama tavsiye vermez; yalnızca oran değişimini anlatır.
- Siyaset ve finansal tavsiye konuları yol haritası gereği hariç.

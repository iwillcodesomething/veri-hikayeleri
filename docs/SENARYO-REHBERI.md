# Senaryo nasıl yazılır

Her video `projects/<id>/script.yaml` dosyasıdır. Üç bölüm:

1. **claims (iddialar):** Anlatımda veya ekranda geçen her rakam burada tanımlanır. `shown` senaryoda yazdığınız hâli ("2,779"), geri kalanı verinin nereden okunacağı.
   - `value`: bir hücre (veri seti, ülke, yıl, sütun)
   - `derived`: güvenli aritmetik ifade (`(b - a) / a * 100`); değişken başka bir iddia da olabilir
   - `first_year`, `peak_year`, `rank`, `count`, `change_rank`: yıl/sıra/sayım iddiaları
   - `assert`, `missing`, `monotonic`: rakamsız cümleler için ("Çin dört ülkenin toplamından fazla", "Lübnan'ın 2025 verisi yok", "pay her yıl arttı")
   - `scale` (ör. 1e9 = milyar), `approx: true` (±%2,5, "about" için), `floor: true` ("more than" için)
2. **long:** uzun videonun bölümleri. Her bölüm: `role` (hook, question, context, build, turn, payoff, caveat, close), `say` (anlatım), `visual` (sahne), isteğe bağlı `chapter`.
3. **shorts:** aynı yapıda 3 kısa video.

Sahne türleri: `title`, `big_number`, `line`, `bars`, `compare`, `stacked`, `dots`, `text`, `multiples`, `endcard`. Grafiklerdeki değerler doğrudan veriden çizilir; büyük rakam sahneleri iddianın `shown` metnini gösterir.

Komutlar:
```
python -m hat dogrula p01-solar   # rakam doğrulama
python -m hat kalite p01-solar    # kalite kapısı (render öncesi)
python -m hat uret p01-solar      # render + paket (build/p01-solar/)
```

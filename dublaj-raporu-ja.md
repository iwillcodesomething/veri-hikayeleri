# Dublaj raporu: v3-health-spending

| Parça | Dil | Motor | Durum | En yüksek hız | Süre (sn) | Tanıma hata oranı |
|---|---|---|---|---|---|---|
| short-1-japan | 日本語 (ja) | piper | ✅ | ×1.30 | 28.5 | - |
| short-2-since-2000 | 日本語 (ja) | piper | ❌ çeviri uzun: t07 (+0.9 sn), son bölüm videonun sonunu geçiyor (+0.4 sn) — kısaltın (hedef karakter: t07 ≤33) | ×1.30 | 37.1 | - |
| short-3-china | 日本語 (ja) | piper | ❌ çeviri uzun: c04c (+0.9 sn), c05 (+0.9 sn) — kısaltın (hedef karakter: c02c ≤6, c04c ≤22) | ×1.30 | 29.5 | - |

Ses kanalları Studio'dan eklenir: docs/DUBLAJ.md. Altyazı ve yerel başlık/açıklama yayın aracıyla (yeni video) ya da `python -m hat yerellestir` ile (yayımlanmış video) gider.

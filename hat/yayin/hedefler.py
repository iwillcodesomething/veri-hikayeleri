"""Hedef tablosu (kanal sahibinin isteği, 28.12.2026): her iyileştirme adımının beklenen katkısı, tarihi ve sınırı.

Tek kaynak `data/deney/hedefler.json`. `python -m hat hedefler` ondan `docs/HEDEFLER.md`'yi yazar; `hat olcum` ölçülebilen
satırların güncel değerini `ozet.md` ve `ozet.json`'a ekler. Durumu makine değiştirmez, yalnız sinyal verir: karar, neden
incelendikten sonra JSON'a yazılır (bekliyor → tuttu / tutmadı → yenilendi). Yalnız standart kütüphane.
"""
from __future__ import annotations

import datetime as dt
import json
import statistics
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
TABLO = KOK / "data" / "deney" / "hedefler.json"
BELGE = KOK / "docs" / "HEDEFLER.md"
DURUMLAR = ("bekliyor", "tuttu", "tutmadı", "yenilendi")
KALMA_IZLENME = 30     # bir Short'un kalması bu kadar izlenmenin altında sayılmaz (rapor.KALMA_EN_AZ ile aynı)
GIRDI = 5              # bundan çok izlenen Short akışa girmiştir (olcum.OLU ile aynı)


def yukle(path: Path = TABLO) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _zaman(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _gun(s: str) -> str:
    d = dt.date.fromisoformat(s)
    return f"{d.day:02d}.{d.month:02d}.{d.year}"


# ------------------------------------------------------------ güncel değer

def _aralik(ozet: dict, olcu: dict, tur: str) -> list[dict]:
    bas, bit = olcu.get("baslangic"), olcu.get("bitis")
    return [v for v in ozet["videolar"] if v["tur"] == tur
            and (not bas or _zaman(v["yayin_utc"]) >= _zaman(bas)) and (not bit or _zaman(v["yayin_utc"]) < _zaman(bit))]


def _olgun(videolar: list[dict]) -> list[int]:
    return [v["ilk_48_saat"]["izlenme"] for v in videolar if v["ilk_48_saat"]["durum"] == "tamam"]


def deger(satir: dict, ozet: dict, analytics: dict) -> dict:
    """{deger, n, metin, tuttu}: ölçülemiyorsa deger ve tuttu None. `tuttu` yalnız sayıyı hedefle karşılaştırır."""
    o, bos = satir.get("olcu"), {"deger": None, "n": 0, "metin": "henüz veri yok", "tuttu": None}
    if not o:
        return {**bos, "metin": "günlük özette ölçülmez"}
    t = o["tur"]
    if t == "hafta":
        x = ozet["son_7_gun"]["yeni_izlenme"]
        return bos if x is None else {"deger": x, "n": None, "metin": str(x), "tuttu": x >= satir["hedef"]}
    if t == "cikan_short":
        son = _zaman(ozet["okuma_utc"])
        x = sum(v["tur"] == "short" and son - _zaman(v["yayin_utc"]) <= dt.timedelta(days=7) for v in ozet["videolar"])
        return {"deger": x, "n": None, "metin": f"{x} Short", "tuttu": x >= satir["hedef"]}
    if t == "kalma":
        a = [analytics.get(v["id"]) for v in _aralik(ozet, o, "short")]
        a = [x for x in a if x and (x.get("izlenme") or 0) >= KALMA_IZLENME and x.get("ilgilenilen") is not None]
        if not a:
            return bos
        x = 100 * sum(i["ilgilenilen"] for i in a) / sum(i["izlenme"] for i in a)
        yeter = len(a) >= satir.get("en_az", 1)
        return {"deger": round(x, 1), "n": len(a), "metin": f"%{x:.0f} ({len(a)} Short)",
                "tuttu": x >= satir["hedef"] if yeter else None}
    if t == "giren":
        a = _olgun(_aralik(ozet, o, "short"))
        if not a:
            return bos
        g = sum(x > GIRDI for x in a)
        x = 100 * g / len(a)
        return {"deger": round(x, 1), "n": len(a), "metin": f"%{x:.0f} ({g}/{len(a)} Short)",
                "tuttu": x >= satir["hedef"] if len(a) >= satir.get("en_az", 1) else None}
    if t == "uzun48":
        a = _olgun(_aralik(ozet, o, "long"))
        if not a:
            return bos
        x = statistics.median(a)
        return {"deger": x, "n": len(a), "metin": f"ortanca {x:g} ({len(a)} video)", "tuttu": x >= satir["hedef"]}
    if t == "konu":
        v = _aralik(ozet, o, "short")
        a, b = (_olgun([x for x in v if x["konu"] == k]) for k in (o["konu"], o["kiyas"]))
        if not a or not b:
            return bos
        x, y = statistics.median(a), statistics.median(b)
        return {"deger": x, "n": len(a) + len(b),
                "metin": f"{o['konu']} {x:g} ({len(a)} Short), {o['kiyas']} {y:g} ({len(b)} Short)",
                "tuttu": x >= satir["hedef"] and x >= satir["oran"] * y}
    if t == "tempo":     # yeni tempoda Short başına ilk 48 saat ÷ önceki dönem, yüzde (ortalama; nüfus gibi hariç konular düşülür)
        def olgun(bas, bit=None):
            return _olgun([v for v in _aralik(ozet, {"baslangic": bas, "bitis": bit}, "short") if v["konu"] not in o["haric"]])
        a, b = olgun(o["baslangic"]), olgun(o["ref_baslangic"], o["baslangic"])
        if not a or not b or not sum(b):
            return bos
        yeni, once = statistics.mean(a), statistics.mean(b)
        x = 100 * yeni / once
        return {"deger": round(x, 1), "n": len(a), "metin": f"%{x:.0f}: Short başına {yeni:.0f} ({len(a)}), önce {once:.0f} ({len(b)})",
                "tuttu": x >= satir["hedef"] if len(a) >= satir.get("en_az", 1) else None}
    if t == "video":
        v = next((v for v in ozet["videolar"] if v["id"] == o["video_id"]), None)
        if not v:
            return {**bos, "metin": "yayında değil"}
        kalma = f", kalma %{v['kalma_yuzde']}" if v.get("kalma_yuzde") is not None else ""
        return {"deger": v["izlenme"], "n": 1, "metin": f"{v['izlenme']} izlenme{kalma}", "tuttu": None}
    raise ValueError(f"bilinmeyen ölçü türü: {t}")


def satirlar(tablo: dict, ozet: dict, analytics: dict) -> list[dict]:
    """Ölçülebilen satırlar. Sinyal yalnız günü gelince verilir; örnek yetmezse karar yerine öyle yazılır."""
    bugun = (_zaman(ozet["okuma_utc"]) + dt.timedelta(hours=3)).date()
    out = []
    for s in tablo["basamaklar"] + tablo["adimlar"]:
        if not s.get("olcu"):
            continue
        d = deger(s, ozet, analytics)
        if s["durum"] != "bekliyor":
            sinyal = f"karar yazıldı: {s['durum']}"
        elif bugun < dt.date.fromisoformat(s["tarih"]):
            sinyal = "günü gelmedi"
        elif d["tuttu"] is None:
            sinyal = "GÜNÜ GELDİ: elle değerlendir"
        elif d["tuttu"]:
            sinyal = "GÜNÜ GELDİ: sayı hedefi tutuyor"
        elif d["deger"] < s["sinir"] or (s.get("sinir_dahil") and d["deger"] == s["sinir"]) or s["olcu"]["tur"] == "konu":
            sinyal = "GÜNÜ GELDİ: tutmadı, nedenini bul"
        else:
            sinyal = "GÜNÜ GELDİ: hedefle sınır arasında, sürdür ve yeniden ölç"
        ad = s.get("ad") or "Son 7 günün izlenmesi"
        out.append({"id": s["id"], "ad": ad, "guncel": d["deger"], "guncel_metin": d["metin"], "ornek": d["n"],
                    "hedef": s.get("hedef_metin") or f"≥ {s['hedef']}", "tarih": s["tarih"], "durum": s["durum"],
                    "sinyal": sinyal})
    return out


def ozet_bolumu(rows: list[dict]) -> str:
    L = ["## Hedefler", "", "Tablo ve kurallar: docs/HEDEFLER.md. Sinyal karar değildir; önce neden aranır.", "",
         "| | Adım | Şu an | Hedef | Gün | Sinyal |", "|---|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['ad']} | {r['guncel_metin']} | {r['hedef']} | {_gun(r['tarih'])} | {r['sinyal']} |"
          for r in rows]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------ belge

GIRIS = """# Hedef tablosu

Bu dosya `data/deney/hedefler.json`'dan üretilir: `python -m hat hedefler`. Elle düzenlenmez.

**Ana hedef: son 7 günde en az 1.000 yeni izlenme.** Düşürülmez. Ara hedefler ona giden basamaklardır ve gerekçesi yazılarak
yenilenebilir. Tahminlerin hepsi az örneğe dayanır (21 Aralık'tan beri 12 Short) ve ölçüldükçe düzeltilir."""

KURAL = """## Günü gelen hedef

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
- "Tahmin et" (A6) tek Short'tur; sonucu yön gösterir, kanıt değildir."""


def belge(t: dict) -> str:
    L = [GIRIS, "", "## Hesap: kabul edilen adımlar nereye çıkarır", "", "| Adım | Haftalık toplam | Katkı | Dayanak |",
         "|---|---:|---:|---|"]
    for h in t["hesap"]:
        katki = "" if h["katki"] is None else f"+{h['katki']}"
        L.append(f"| {h['ad']} | {h['toplam']} | {katki} | {h['not']} |")
    son = t["hesap"][-1]["toplam"]
    L += ["", f"**Hepsi tutarsa haftada yaklaşık {son}.** Katkılar sırayla eklendi: her adım bir öncekinin üstüne "
          "hesaplandı, aynı izlenme iki kez sayılmadı.", "", "Onay bekleyen ek adım:", "", "| | Ek adım | Beklenen katkı | Onay | Karar günü |",
          "|---|---|---|---|---|"]
    L += [f"| {e['id']} | {e['ad']} | {e['katki']} | {e['onay']} | {e['karar']} |" for e in t["oneriler"]]
    L += ["", "Son 12 Short'un dağılımıyla yapılan benzetimde bir haftanın 1.000'i geçme olasılığı %57; üçüncü Short "
          "izlenmeyi bölüp Short başına %25 düşürürse %12.", "", "Üretim ve yuvalar: docs/URETIM-PLANI-2027-01.md.", "",
          "## Haftalık basamaklar", "", "| | Gün | Hedef | Tutmadı sınırı | Durum | Not |", "|---|---|---:|---:|---|---|"]
    L += [f"| {b['id']} | {_gun(b['tarih'])} | {b['hedef']} | < {b['sinir']} | {b['durum']} | {b['not']} |"
          for b in t["basamaklar"]]
    L += ["", "Hedef ile sınır arasında kalan hafta \"tutmadı\" sayılmaz; yöntem sürer, basamak bir hafta sonra yeniden "
          "ölçülür.", "", "## Adımlar", "", "| | Adım | Şu an (28.12.2026 20:40) | Beklenen katkı | Hedef | Gün | Tutmadı "
          "sınırı | Durum |", "|---|---|---|---|---|---|---:|---|"]
    L += [f"| {a['id']} | {a['ad']} | {a['simdi']} | {a['katki']} | {a['hedef_metin']} | {_gun(a['tarih'])} | "
          f"{'≤' if a.get('sinir_dahil') else '<'} {a['sinir']} | {a['durum']} |" for a in t["adimlar"]]
    L += ["", "| | Nasıl ölçülür | Tutmazsa ilk bakılacak | Sonra denenecek |", "|---|---|---|---|"]
    L += [f"| {a['id']} | {a['yontem']} | {a['neden']} | {a['yedek']} |" for a in t["adimlar"]]
    L += ["", KURAL, "", "## Geçmiş", ""]
    L += [f"- {_gun(g['tarih'])} {g['id']}: {g['eski']} → {g['yeni']}. Ölçülen: {g['olculen']}. Neden: {g['neden']}"
          for g in t["gecmis"]] or ["Henüz değişiklik yok."]
    return "\n".join(L) + "\n"

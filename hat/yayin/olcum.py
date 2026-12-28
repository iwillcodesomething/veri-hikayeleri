"""Günde iki kez alınan salt okunur ölçüm (haftalık 1.000 izlenme hedefi).

Yalnız okuma çağrıları yapar: channels/playlistItems/videos.list ve reports.query. Her okuma `olcumler` dalında tarihli
bir JSON olur; `ozet.json` ve `ozet.md` bütün okumalardan yeniden hesaplanır (docs/OLCUM-VE-KONU-SECIMI.md, "Günlük
ölçüm"). Dal herkese açık olduğu için yalnız yayındaki videolar yazılır; zamanlanmış ve gizli videolar girmez.
"""
from __future__ import annotations

import datetime as dt
import json
import statistics
from pathlib import Path
from zoneinfo import ZoneInfo

from . import hedefler
from .google import ApiError, Client
from .rapor import (KALMA_EN_AZ, SHORT_MAX_SEC, channel_videos, engaged_views, etkin_izleme, iso_duration, kalma,
                    query)

HEDEF = 1000                       # haftalık yeni izlenme (kanal sahibinin hedefi, 28.12.2026)
PASIFIK = ZoneInfo("America/Los_Angeles")   # Analytics günleri Pasifik gece yarısında başlar
ISTANBUL = ZoneInfo("Europe/Istanbul")
BASLANGIC = dt.date(2026, 12, 15)  # kanalın ilk videosundan önce: birikimli toplam için
YAKIN = dt.timedelta(hours=4)      # 168 saat önceki okuma bu kadar yakınsa sayaç farkı kullanılır
OLU = 5                            # bu kadar ya da daha az izlenme: akışa girmedi
GRUP_EN_AZ = 5                     # tutan/tutmayan ayrımı için en az Short; konu ortancasında altı "az örnek"
SAAT = dt.timedelta(hours=1)

# Başlıktan konu: ilk eşleşen kazanır (enerji önce, çünkü "power" / "electricity" ülke adlarıyla birlikte geçiyor).
KONULAR = [("güneş", ("solar", "the sun")), ("enerji", ("coal", "wind", "electricity", "nuclear")),
           ("sağlık", ("health", "life expectancy", "outlive", "lives", "born elsewhere", "years of life", "12 years apart")),
           ("şehirler", ("cities", "urban", "countryside")),
           ("teknoloji", ("internet", "online", "offline", "phone")),
           ("para", ("rich", "poor", "earns", "gdp", "income")), ("iş", ("hours a week", "working")),
           ("nüfus", ("people", "children", "kids", "billion", "grows", "growing", "population", "disappearing"))]


def konu(baslik: str) -> str:
    t = baslik.lower()
    return next((k for k, sozler in KONULAR if any(s in t for s in sozler)), "diğer")


def zaman(metin: str) -> dt.datetime:
    return dt.datetime.fromisoformat(metin.replace("Z", "+00:00"))


def yaz(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tr(t: dt.datetime) -> str:
    return t.astimezone(ISTANBUL).strftime("%d.%m.%Y %H:%M")


# ------------------------------------------------------------ okuma

def oku(client: Client, simdi: dt.datetime | None = None) -> dict:
    """Bir okuma: canlı sayaçlar ve (gecikmeli) Analytics. Analytics okunamazsa sayaçlar yine yazılır."""
    simdi = simdi or dt.datetime.now(dt.timezone.utc)
    ch, vids = channel_videos(client)
    st = ch.get("statistics", {})
    acik = []
    for v in vids:
        if v.get("status", {}).get("privacyStatus") != "public":
            continue
        sure = iso_duration(v["contentDetails"].get("duration", ""))
        acik.append({"id": v["id"], "baslik": v["snippet"]["title"], "yayin_utc": v["snippet"].get("publishedAt"),
                     "tur": "short" if 0 < sure <= SHORT_MAX_SEC else "long", "sure_sn": sure,
                     "izlenme": int(v.get("statistics", {}).get("viewCount", 0))})
    son = simdi.astimezone(PASIFIK).date()
    try:
        gunluk = [{"gun": r["day"], "izlenme": int(r["views"])}
                  for r in query(client, BASLANGIC, son, ("views",), dimensions="day", sort="day")]
        ids = {v["id"] for v in acik}
        tek = {r["video"]: r for r in query(client, BASLANGIC, son, ("views", "averageViewPercentage"),
                                            dimensions="video", sort="-views", max_results=200) if r["video"] in ids}
        engaged = engaged_views(client, BASLANGIC, son)
        while gunluk and not gunluk[-1]["izlenme"]:      # henüz işlenmemiş günler 0 ya da boş gelir
            gunluk.pop()
        analytics = {"son_gun": gunluk[-1]["gun"] if gunluk else None, "gunluk": gunluk,
                     "videolar": {k: {"izlenme": int(r["views"]), "ort_izleme_yuzde": r["averageViewPercentage"],
                                      "ilgilenilen": engaged.get(k)} for k, r in tek.items()}}
    except ApiError as err:
        analytics = {"son_gun": None, "gunluk": [], "videolar": {}, "hata": f"HTTP {err.status}"}
    return {"surum": 1, "okuma_utc": yaz(simdi), "kaynak": "canli",
            "kanal": {"abone": int(st.get("subscriberCount", 0)), "sayac": int(st.get("viewCount", 0))},
            "videolar": acik, "analytics": analytics}


# ------------------------------------------------------------ hesap

def toplam(okuma: dict) -> int:
    """Yayındaki videoların sayaç toplamı. Kanal sayacı saatlerce geriden gelebildiği için o kullanılmaz."""
    return sum(v["izlenme"] for v in okuma["videolar"])


def son_yedi_gun(okumalar: list[dict]) -> dict:
    """Son 7 günde gelen yeni izlenme.

    168 saat öncesine ±4 saat yakın bir okuma varsa iki okumanın farkı. Yoksa Analytics'in kesinleşen günleri, artı
    Analytics'in bittiği andan bu yana sayaçların eklediği kısım; o durumda dönem en yakın Pasifik gece yarısında başlar."""
    son = okumalar[-1]
    t1 = zaman(son["okuma_utc"])
    hedef_an = t1 - 168 * SAAT
    eski = min(okumalar, key=lambda o: abs(zaman(o["okuma_utc"]) - hedef_an))
    t0 = zaman(eski["okuma_utc"])
    if abs(t0 - hedef_an) <= YAKIN:
        yeni, yontem, kesin, ek = toplam(son) - toplam(eski), "sayac_farki", None, None
    else:
        a = son["analytics"]
        if not a["gunluk"]:
            return {"yeni_izlenme": None, "hedef": HEDEF, "yontem": "bilinmiyor",
                    "neden": "7 gün önceye yakın okuma ve Analytics verisi yok"}
        g = hedef_an.astimezone(PASIFIK)
        gun = g.date() + dt.timedelta(days=1 if g.hour >= 12 else 0)
        t0 = dt.datetime.combine(gun, dt.time(), PASIFIK)
        kesin = sum(r["izlenme"] for r in a["gunluk"] if r["gun"] >= gun.isoformat())
        ek = max(0, toplam(son) - sum(r["izlenme"] for r in a["gunluk"]))
        yeni, yontem = kesin + ek, "analytics_arti_sayac"
    return {"yeni_izlenme": yeni, "hedef": HEDEF, "fark": yeni - HEDEF, "yontem": yontem,
            "baslangic_utc": yaz(t0), "bitis_utc": son["okuma_utc"], "saat": round((t1 - t0) / SAAT, 1),
            "analytics_kesinlesen": kesin, "sayacla_tamamlanan": ek, "analytics_son_gun": son["analytics"]["son_gun"]}


def ilk_48_saat(okumalar: list[dict], video: dict) -> dict:
    """Yayından sonraki ilk 48 saatteki izlenme: 48. saatin iki yanındaki okumalar alt ve üst sınırdır."""
    yayin, son = zaman(video["yayin_utc"]), zaman(okumalar[-1]["okuma_utc"])
    sinir, yas = yayin + 48 * SAAT, (son - yayin) / SAAT
    seri = [(zaman(o["okuma_utc"]), v["izlenme"]) for o in okumalar for v in o["videolar"]
            if v["id"] == video["id"] and zaman(o["okuma_utc"]) >= yayin]
    if yas < 48:
        return {"durum": "suruyor", "saat": round(yas, 1), "izlenme": seri[-1][1]}
    once, sonra = [x for x in seri if x[0] <= sinir], [x for x in seri if x[0] >= sinir]
    ust = sonra[0][1]
    if not once:
        # Hiç erken okuma yok: üst sınır yalnız 48. saate yakınsa ya da zaten çok küçükse bilgi verir.
        if sonra[0][0] - sinir > 24 * SAAT and ust > OLU:
            return {"durum": "bilinmiyor", "en_cok": ust}
        return {"durum": "tamam", "alt": 0 if ust > OLU else ust, "ust": ust, "izlenme": ust}
    alt = min(once[-1][1], ust)
    ust = max(once[-1][1], ust)
    return {"durum": "tamam", "alt": alt, "ust": ust, "izlenme": round((alt + ust) / 2)}


def video_satirlari(okumalar: list[dict]) -> list[dict]:
    son = okumalar[-1]
    out = []
    for v in son["videolar"]:
        a = son["analytics"]["videolar"].get(v["id"], {})
        r = {"views": a.get("izlenme"), "engagedViews": a.get("ilgilenilen"),
             "averageViewPercentage": a.get("ort_izleme_yuzde")}
        yeter = (a.get("izlenme") or 0) >= KALMA_EN_AZ and a.get("ilgilenilen") is not None
        out.append({**v, "konu": konu(v["baslik"]), "ilk_48_saat": ilk_48_saat(okumalar, v),
                    "kalma_yuzde": round(100 * kalma(r)) if yeter else None,
                    "etkin_izleme_yuzde": round(etkin_izleme(r)) if yeter else None})
    return sorted(out, key=lambda v: v["yayin_utc"], reverse=True)


def tutanlar(satirlar: list[dict]) -> dict:
    """48 saati dolmuş Short'ların ortancasına göre: ≥ 1,5 katı tuttu, ≤ yarısı tutmadı. 5 Short'tan azsa ayrılmaz."""
    olgun = [v for v in satirlar if v["tur"] == "short" and v["ilk_48_saat"]["durum"] == "tamam"]
    if len(olgun) < GRUP_EN_AZ:
        return {"yeterli": False, "olgun_short": len(olgun), "en_az": GRUP_EN_AZ}
    n = {v["id"]: v["ilk_48_saat"]["izlenme"] for v in olgun}
    orta = statistics.median(n.values())
    konular: dict[str, list[int]] = {}
    for v in olgun:
        konular.setdefault(v["konu"], []).append(n[v["id"]])
    sirali = sorted(olgun, key=lambda v: -n[v["id"]])
    return {"yeterli": True, "olgun_short": len(olgun), "ortanca": orta,
            "tutan": [v["id"] for v in sirali if n[v["id"]] >= 1.5 * orta and n[v["id"]] > OLU],
            "tutmayan": [v["id"] for v in sirali if n[v["id"]] <= orta / 2],
            "akisa_girmeyen": [v["id"] for v in sirali if n[v["id"]] <= OLU],
            "konular": [{"konu": k, "short": len(x), "ortanca": statistics.median(x), "az_ornek": len(x) < GRUP_EN_AZ}
                        for k, x in sorted(konular.items(), key=lambda kv: -statistics.median(kv[1]))]}


def ozetle(okumalar: list[dict]) -> dict:
    okumalar = sorted(okumalar, key=lambda o: o["okuma_utc"])
    son = okumalar[-1]
    satirlar = video_satirlari(okumalar)
    return {"surum": 1, "okuma_utc": son["okuma_utc"], "okuma_tr": tr(zaman(son["okuma_utc"])),
            "okuma_sayisi": len(okumalar), "toplam_izlenme": toplam(son), "abone": son["kanal"]["abone"],
            "son_7_gun": son_yedi_gun(okumalar), "analytics_son_gun": son["analytics"]["son_gun"],
            "analytics_hata": son["analytics"].get("hata"), "kiyas": tutanlar(satirlar), "videolar": satirlar}


def hedef_ekle(o: dict, okumalar: list[dict], tablo: dict | None = None) -> dict:
    """Hedef satırlarının güncel değeri. Tablo okunamazsa ölçüm yine yazılır, hata özete düşer."""
    try:
        son = max(okumalar, key=lambda x: x["okuma_utc"])
        o["hedefler"] = hedefler.satirlar(tablo or hedefler.yukle(), o, son["analytics"]["videolar"])
    except (OSError, ValueError, KeyError) as err:
        o["hedefler"], o["hedef_hatasi"] = [], f"{type(err).__name__}: {err}"
    return o


# ------------------------------------------------------------ yazım

def _48(x: dict) -> str:
    if x["durum"] == "suruyor":
        return f"{x['izlenme']} (ilk {x['saat']:.0f} saat)"
    if x["durum"] == "bilinmiyor":
        return f"bilinmiyor (en çok {x['en_cok']})"
    return str(x["ust"]) if x["alt"] == x["ust"] else f"{x['alt']}–{x['ust']}"


def markdown(o: dict) -> str:
    h, k = o["son_7_gun"], o["kiyas"]
    ad = {v["id"]: v["baslik"] for v in o["videolar"]}
    n48 = {v["id"]: _48(v["ilk_48_saat"]) for v in o["videolar"]}
    L = ["# Curvelore ölçümü", "",
         f"Okuma saati: **{o['okuma_tr']} (TR)**, {o['okuma_utc']}. 18 saatten eskiyse sayılar güncel sayılmaz.", ""]
    if h["yeni_izlenme"] is None:
        L += [f"Son 7 gün: **bilinmiyor** ({h['neden']}).", ""]
    else:
        L += [f"Son 7 gün: **{h['yeni_izlenme']} / {h['hedef']}** yeni izlenme (fark {h['fark']:+d}).",
              f"Dönem: {tr(zaman(h['baslangic_utc']))} – {tr(zaman(h['bitis_utc']))} TR ({h['saat']:g} saat). " +
              ("Yöntem: iki okumanın sayaç farkı." if h["yontem"] == "sayac_farki" else
               f"Yöntem: {h['analytics_kesinlesen']} Analytics'te kesinleşti (son gün {h['analytics_son_gun']}), "
               f"{h['sayacla_tamamlanan']} sayaçtan tamamlandı."), ""]
    L += [f"Toplam izlenme: {o['toplam_izlenme']} · Abone: {o['abone']} · Video: {len(o['videolar'])}"]
    if o["analytics_hata"]:
        L += ["", f"Analytics bu okumada alınamadı ({o['analytics_hata']}); kalma sütunu boş."]
    L += ["", "## Tutan ve tutmayan Short'lar", ""]
    if not k["yeterli"]:
        L += [f"48 saati dolmuş {k['olgun_short']} Short var; ayrım için en az {k['en_az']} gerekli."]
    else:
        L += [f"48 saati dolmuş {k['olgun_short']} Short; ilk 48 saatin ortancası {k['ortanca']:g} izlenme.", ""]
        for baslik, liste in (("Tutan (ortancanın en az 1,5 katı)", k["tutan"]),
                              ("Tutmayan (ortancanın en çok yarısı)", k["tutmayan"])):
            L += [f"**{baslik}:**", ""] + ([f"- {ad[i]}: {n48[i]}" for i in liste] or ["- yok"]) + [""]
        L += [f"Akışa girmeyen (≤ {OLU} izlenme): {len(k['akisa_girmeyen'])}.", "",
              "| Konu | Short | Ortanca (48 saat) | |", "|---|---:|---:|---|"]
        L += [f"| {x['konu']} | {x['short']} | {x['ortanca']:g} | {'az örnek' if x['az_ornek'] else ''} |"
              for x in k["konular"]]
    if o.get("hedefler"):
        L += ["", hedefler.ozet_bolumu(o["hedefler"]).rstrip()]
    elif o.get("hedef_hatasi"):
        L += ["", f"Hedef tablosu okunamadı ({o['hedef_hatasi']})."]
    L += ["", "## Videolar", "",
          f"Kalma, Analytics'in son gününe kadar ({o['analytics_son_gun'] or 'yok'}) ve en az {KALMA_EN_AZ} izlenmede "
          "yazılır; boşsa bilinmiyor.", "",
          "| Yayın (TR) | Tür | Başlık | Konu | Toplam | İlk 48 saat | Kalma | Etkin izleme |",
          "|---|---|---|---|---:|---:|---:|---:|"]

    def y(x):
        return "" if x is None else f"%{x}"
    for v in o["videolar"]:
        L.append(f"| {tr(zaman(v['yayin_utc']))} | {'Short' if v['tur'] == 'short' else 'Uzun'} | "
                 f"{v['baslik'].replace('|', '/')} | {v['konu']} | {v['izlenme']} | {n48[v['id']]} | "
                 f"{y(v['kalma_yuzde'])} | {y(v['etkin_izleme_yuzde'])} |")
    return "\n".join(L) + "\n"


def okumalari_yukle(dizin: Path) -> list[dict]:
    return sorted((json.loads(p.read_text(encoding="utf-8")) for p in dizin.glob("okumalar/*/*.json")),
                  key=lambda o: o["okuma_utc"])


def okumayi_kaydet(dizin: Path, okuma: dict) -> Path:
    t = zaman(okuma["okuma_utc"])
    p = dizin / "okumalar" / t.strftime("%Y-%m-%d") / f"{t.strftime('%H%M')}Z.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(okuma, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


def calistir(client: Client, dizin: Path, simdi: dt.datetime | None = None) -> dict:
    """Oku, kaydet, bütün okumalardan özeti yeniden yaz."""
    okumayi_kaydet(dizin, oku(client, simdi))
    okumalar = okumalari_yukle(dizin)
    o = hedef_ekle(ozetle(okumalar), okumalar)
    (dizin / "ozet.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (dizin / "ozet.md").write_text(markdown(o), encoding="utf-8")
    return o

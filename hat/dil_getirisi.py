"""V16: dil getirisi ve dublaj verimliliği.

**Getiri:** YouTube Analytics altyazı ya da ses dili kırılımı vermiyor; vekil olarak ülke kırılımı kullanılır. Her dil
için o dilin konuşulduğu ülkeler (`LANG_COUNTRIES`, yalnız dilin açık çoğunluk olduğu ülkeler) toplanır ve o dilde
yerel başlık/altyazısı olan videolardaki izlenme payı hesaplanır. Bu bir **vekildir**: İspanya'dan gelen izleyicinin
İspanyolca altyazıyı açtığı anlamına gelmez; rapor bunu açıkça yazar.

**Maliyet:** dublaj işlerinin raporları (`dublaj-cikti/<proje>[-b|-c]-<dil>` dallarındaki `dublaj-raporu-<dil>.json`):
iş sayısı (yeniden denemeler dahil), başarısız iş oranı, en yüksek hızlandırma, kısaltma isteyen bölüm sayısı,
konuşma tanıma hata oranı (ölçüldüyse).

**Karar (dil başına):** kanalın dönemdeki toplam izlenmesi < 1.000 → VERİ YETERSİZ (ülke payları gürültü). Pay ≥ %3 →
TUT, DUBLAJ ÖNCELİKLİ; %1–3 → TUT (altyazı ve başlık yeter, dublaj sırada); < %1 ve dil en az 28 gündür yayındaki
videolarda → DUBLAJI BIRAK (altyazı ucuz, kalır); aksi hâlde İZLE. Dublaj ses kanalı kanalda henüz açık olmadığı için
(Studio "Gelişmiş özellikler") dublajın kendi getirisi ölçülemez; karar yalnız yerelleştirilmiş başlık/altyazı
getirisine dayanır.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
from pathlib import Path

from .diller import LANGS
from .olcum import VERI_YETERSIZ, write_pair

EN_AZ_TOPLAM = 1000
PAY_DUBLAJ = 3.0
PAY_TUT = 1.0
OLGUN_GUN = 28

LANG_COUNTRIES = {
    "es": "ES MX AR CO PE VE CL EC GT CU BO DO HN PY SV NI CR PA UY PR".split(),
    "pt": "BR PT AO MZ".split(),
    "hi": ["IN"],
    "ar": "SA EG AE IQ JO KW QA OM BH LB SY YE LY DZ MA TN SD PS".split(),
    "id": ["ID"],
    "fr": "FR CI SN CM CD ML BF NE TG BJ MG HT".split(),
    "de": "DE AT".split(),
    "ja": ["JP"],
    "ru": "RU BY KZ KG".split(),
    "tr": ["TR"],
}
ENGINE = {"es": "Kokoro", "pt": "Kokoro", "fr": "Kokoro", "hi": "Kokoro", "de": "Piper", "ja": "Piper",
          "ru": "Chatterbox", "ar": "Chatterbox", "tr": "Chatterbox", "id": "Chatterbox"}
DUB_BRANCH = re.compile(r"^(?:origin/)?dublaj-cikti/(?P<proje>.+?)(?:-(?P<deneme>[b-z]))?-(?P<dil>[a-z]{2})$")


# ------------------------------------------------------------------ toplama (yalnız okuma)

def collect(client, days: int = 28, end: dt.date | None = None) -> dict:
    """Video başına yerel diller (Data API, 50 videoda 1 birim) ve ülke kırılımı (Analytics)."""
    from .yayin.google import API
    from .yayin.rapor import channel_videos, iso_duration, query
    from .yayin.paket import SHORT_MAX_SEC
    end = end or (dt.date.today() - dt.timedelta(days=2))
    start = end - dt.timedelta(days=days - 1)
    _, vids = channel_videos(client)
    locs: dict[str, list[str]] = {}
    ids = [v["id"] for v in vids]
    for i in range(0, len(ids), 50):
        d = client.get(f"{API}/videos", {"part": "localizations", "id": ",".join(ids[i:i + 50])}, where="videos.list")
        for it in d.get("items", []):
            locs[it["id"]] = sorted((it.get("localizations") or {}).keys())
    rows = []
    for v in vids:
        countries = {r["country"]: int(r.get("views", 0)) for r in
                     query(client, start, end, ("views",), dimensions="country", filters=f"video=={v['id']}")}
        dur = iso_duration(v.get("contentDetails", {}).get("duration", ""))
        rows.append({"id": v["id"], "baslik": v["snippet"]["title"], "yayin": v["snippet"].get("publishedAt", "")[:10],
                     "tur": "short" if 0 < dur <= SHORT_MAX_SEC else "long", "diller": locs.get(v["id"], []),
                     "ulkeler": countries})
    return {"donem": [start.isoformat(), end.isoformat()], "videolar": rows}


def _git(args: list[str], cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def dub_reports_from_git(repo: Path, git=_git) -> list[dict]:
    """Yerel klondaki `origin/dublaj-cikti/*` dallarından dublaj raporlarını okur (önce `git fetch` gerekir)."""
    out = []
    for ref in git(["for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/dublaj-cikti"], repo).split():
        m = DUB_BRANCH.match(ref)
        if not m:
            continue
        try:
            rows = json.loads(git(["show", f"{ref}:dublaj-raporu-{m['dil']}.json"], repo))
        except (subprocess.CalledProcessError, ValueError):
            continue
        for r in rows:
            out.append({**r, "proje": m["proje"], "deneme": m["deneme"] or "a", "dil": m["dil"]})
    return out


# ------------------------------------------------------------------ analiz

def dub_cost(reports: list[dict]) -> dict[str, dict]:
    out = {}
    for lang in LANGS:
        rs = [r for r in reports if r["dil"] == lang]
        if not rs:
            out[lang] = {"is": 0}
            continue
        cers = [float(r["cer"]) for r in rs if r.get("cer") is not None]
        out[lang] = {"is": len(rs), "basarisiz": sum(1 for r in rs if not r.get("ok")),
                     "yeniden_deneme": sum(1 for r in rs if r.get("deneme", "a") != "a"),
                     "kisaltma_bolum": sum(len(r.get("budget") or []) for r in rs),
                     "en_yuksek_hiz": max(float(r.get("max_speed") or 1) for r in rs),
                     "cer": round(sum(cers) / len(cers), 3) if cers else None, "motor": ENGINE.get(lang)}
    return out


def analyze(data: dict, reports: list[dict] | None = None) -> dict:
    end = dt.date.fromisoformat(data["donem"][1])
    vids = data.get("videolar", [])
    total = sum(sum(v["ulkeler"].values()) for v in vids)
    cost = dub_cost(reports or [])
    langs = {}
    for lang, cc in LANG_COUNTRIES.items():
        loc = [v for v in vids if lang in v.get("diller", [])]
        loc_total = sum(sum(v["ulkeler"].values()) for v in loc)
        lang_views = sum(v["ulkeler"].get(c, 0) for v in loc for c in cc)
        ages = [(end - dt.date.fromisoformat(v["yayin"])).days for v in loc if v.get("yayin")]
        share = 100 * lang_views / loc_total if loc_total else None
        if total < EN_AZ_TOPLAM or share is None:
            verdict = VERI_YETERSIZ
        elif share >= PAY_DUBLAJ:
            verdict = "TUT, DUBLAJ ÖNCELİKLİ"
        elif share >= PAY_TUT:
            verdict = "TUT (altyazı yeter)"
        elif ages and max(ages) >= OLGUN_GUN:
            verdict = "DUBLAJI BIRAK"
        else:
            verdict = "İZLE"
        langs[lang] = {"video": len(loc), "izlenme": lang_views, "pay_yuzde": None if share is None else round(share, 2),
                       "karar": verdict, "maliyet": cost.get(lang, {"is": 0})}
    note = (f"Kanalın dönemdeki toplam izlenmesi {total}; ülke payları için en az {EN_AZ_TOPLAM} gerekli."
            if total < EN_AZ_TOPLAM else "")
    return {"donem": data["donem"], "toplam_izlenme": total, "diller": langs, "not": note}


def render_markdown(res: dict) -> str:
    lines = ["# Dil getirisi ve dublaj verimliliği (V16)", "",
             f"Dönem: {' – '.join(res['donem'])}. Toplam izlenme (ülke kırılımı): {res['toplam_izlenme']}.", ""]
    if res["not"]:
        lines += [f"**{VERI_YETERSIZ}:** {res['not']}", ""]
    lines += ["Pay = o dilde yerel başlık/altyazısı olan videolarda, dilin konuşulduğu ülkelerden gelen izlenme payı "
              "(vekil ölçü; altyazının açıldığını göstermez).", "",
              "| Dil | Video | İzlenme | Pay | Karar | Dublaj parçası (sığmayan / yeniden deneme) | Kısaltma istenen bölüm | En yüksek hız |",
              "|---|---|---|---|---|---|---|---|"]
    for lang, d in res["diller"].items():
        c = d["maliyet"]
        job = f"{c['is']} ({c.get('basarisiz', 0)} / {c.get('yeniden_deneme', 0)})" if c["is"] else "-"
        pay = "-" if d["pay_yuzde"] is None else f"%{d['pay_yuzde']:.1f}"
        speed = f"×{c['en_yuksek_hiz']:.2f}" if c["is"] else "-"
        lines.append(f"| {lang} ({ENGINE.get(lang, '?')}) | {d['video']} | {d['izlenme']} | {pay} | {d['karar']} | "
                     f"{job} | {c.get('kisaltma_bolum', '-') if c['is'] else '-'} | {speed} |")
    lines += ["", "Dublaj ses kanalı kanalda henüz açık değil (Studio \"Gelişmiş özellikler\"); dublajın kendi getirisi "
              "ölçülemiyor. Karar kuralı: docs/OLCUM-V14-V18.md §V16."]
    return "\n".join(lines) + "\n"


def write(res: dict, out_dir: Path, raw: dict | None = None) -> list[Path]:
    paths = write_pair(out_dir, "dil-getirisi", render_markdown(res), res)
    if raw is not None:
        p = Path(out_dir) / "dil-verisi.json"
        p.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        paths.append(p)
    return paths

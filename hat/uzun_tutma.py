"""V15: uzun video tutma — iki format kuralı ve ölçüm.

Kurallar (altyazının gerçek zamanlamasıyla denetlenir, senaryo biçiminden bağımsız):
1. **Ana rakam ilk 30 sn'de:** başlıktaki ilk rakam (başlıkta rakam yoksa herhangi bir rakam) ilk 30 saniyede
   söyleniyor.
2. **75–105 sn arasında yeniden kanca:** bu pencerede başlayan bir cümle soru soruyor ya da merak açan bir kalıpla
   ("here's", "but …", "the twist" …) ilerisini vaat ediyor. Yeni gelen izleyicilerin çoğu ilk 1–2 dakikada çıkar;
   90. saniye, açılış vaadinin yenilenmesi gereken yerdir.

Üretimde Format V3 uzun videoları için kalite kapısına **uyarı** olarak girer (üretimi durdurmaz); `hat uzun-tutma
kontrol` aynı denetimi bir paket üzerinde yapar ve kural tutmazsa 1 döner.

Ölçüm: hedef ortalama izlenme ≥ %25. Haftalık rapor JSON'u (ortalama izlenme yüzdesi) ve aynı klasördeki
`tutma.json` (V1 eğrisi) okunur; 30. ve 90. saniyede kalan izleyici eğriden okunur. Veri yetersizse karar
"VERİ YETERSİZ"dir.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .olcum import VERI_YETERSIZ, mature, report_end, stat, write_pair

HEDEF_YUZDE = 25.0
ANA_RAKAM_SN = 30.0
KANCA_PENCERE = (75.0, 105.0)
OLGUNLUK_GUN = 7
EN_AZ_IZLENME = 50
EN_AZ_VIDEO = 2

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
HOOK_PHRASES = re.compile(
    r"\b(here'?s (the|what|why|where|how)|but (here|that|this|the|wait|why|what)|the (twist|catch|real|surprising|strange)"
    r"|wait|what (nobody|no one|most people)|that'?s not (all|the)|it gets|this is where|here is where"
    r"|keep (that|this) (number|in mind)|remember (that|this) number|we'?ll come back|by the end)\b", re.I)


def _cues(srt: str) -> list[tuple[float, float, str]]:
    from .yayin.tutma import _srt_cues
    return _srt_cues(srt)


def _norm_num(s: str) -> str:
    return s.replace(",", "").rstrip(".")


def main_number(title: str) -> str | None:
    m = NUMBER.search(title or "")
    return _norm_num(m.group(0)) if m else None


def check_srt(srt: str, title: str) -> list[dict]:
    """İki kural için [{kural, ok, ayrinti}] döner."""
    cues = _cues(srt)
    first30 = [c for c in cues if c[0] < ANA_RAKAM_SN]
    nums30 = [_norm_num(n) for c in first30 for n in NUMBER.findall(c[2])]
    want = main_number(title)
    if want:
        ok = want in nums30
        at = next((c[0] for c in first30 if want in [_norm_num(n) for n in NUMBER.findall(c[2])]), None)
        detail = (f"başlıktaki {want} {at:.0f}. sn'de söyleniyor" if ok else
                  f"başlıktaki {want} ilk {ANA_RAKAM_SN:.0f} sn'de yok (ilk 30 sn'deki rakamlar: "
                  f"{', '.join(nums30[:6]) or '-'})")
    else:
        ok = bool(nums30)
        detail = ("başlıkta rakam yok; ilk 30 sn'de rakam: " + ", ".join(nums30[:3])) if ok else \
            "başlıkta rakam yok ve ilk 30 sn'de hiç rakam söylenmiyor"
    out = [{"kural": f"Ana rakam ilk {ANA_RAKAM_SN:.0f} sn'de", "ok": ok, "ayrinti": detail}]
    a, b = KANCA_PENCERE
    window = [c for c in cues if a <= c[0] <= b]
    hit = next((c for c in window if c[2].rstrip().endswith("?") or HOOK_PHRASES.search(c[2])), None)
    if hit:
        detail = f"{hit[0]:.0f}. sn: \"{hit[2][:80]}\""
    elif not window:
        detail = f"{a:.0f}–{b:.0f} sn arasında altyazı yok (video kısa mı?)"
    else:
        detail = (f"{a:.0f}–{b:.0f} sn arasında soru ya da merak açan cümle yok; ilk cümle: \"{window[0][2][:80]}\". "
                  "Örnek: \"But here's the part that surprised us.\" ya da bir soru.")
    out.append({"kural": f"{a:.0f}–{b:.0f} sn arasında yeniden kanca", "ok": hit is not None, "ayrinti": detail})
    return out


def gate_checks(g, title: str, srt: str) -> None:
    """Format V3 kalite kapısına uyarı olarak ekler (hat/ozgunluk.long_timing_checks çağırır)."""
    for r in check_srt(srt, title):
        g.add("5. Format V3 — izlenme süresi", f"V15: {r['kural']}", r["ok"], r["ayrinti"], warn_only=True)


def check_package(folder: Path) -> tuple[bool, str]:
    from .yayin.paket import discover
    items = [i for i in discover(Path(folder), use_probe=False) if i.kind == "long"]
    if not items:
        return False, f"{folder}: pakette uzun video yok"
    lines, ok = [], True
    for it in items:
        if not it.srt:
            lines.append(f"{it.key}: İngilizce altyazı yok, denetlenemedi")
            ok = False
            continue
        for r in check_srt(it.srt.read_text(encoding="utf-8"), it.title):
            ok &= r["ok"]
            lines.append(f"{'tamam' if r['ok'] else 'EKSİK'}: {it.key}: {r['kural']} — {r['ayrinti']}")
    return ok, "\n".join(lines)


# ------------------------------------------------------------------ ölçüm

def _remaining(points: list, duration: float, sec: float) -> float | None:
    """V1 eğrisinden (oran, audienceWatchRatio, …) belirli saniyedeki kalan izleyici oranı (doğrusal ara değer)."""
    if not points or not duration:
        return None
    x = sec / duration
    pts = sorted((float(p[0]), float(p[1])) for p in points)
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0) if x1 > x0 else y0
    return None


def measure(data: dict, curves: dict | None = None, srts: dict[str, str] | None = None) -> dict:
    end = report_end(data)
    longs = [r for r in data.get("videolar", []) if r.get("tur") == "long"]
    ripe = [r for r in mature(longs, end, OLGUNLUK_GUN) if float(r.get("views", 0)) >= EN_AZ_IZLENME]
    notes = []
    if len(longs) > len(ripe):
        notes.append(f"{len(longs) - len(ripe)} uzun video {OLGUNLUK_GUN} günden yeni ya da {EN_AZ_IZLENME} "
                     "izlenmenin altında; sayılmadı.")
    curve_by_id = {v["id"]: v for v in (curves or {}).get("videolar", [])}
    rows = []
    for r in ripe:
        c = curve_by_id.get(r["id"], {})
        dur = float(r.get("sure_sn") or c.get("duration") or 0)
        k30 = _remaining(c.get("points", []), dur, 30)
        k90 = _remaining(c.get("points", []), dur, 90)
        fmt = None
        if srts and r["baslik"] in srts:
            fmt = all(x["ok"] for x in check_srt(srts[r["baslik"]], r["baslik"]))
        rows.append({"id": r["id"], "baslik": r["baslik"], "yayin": r["yayin"], "izlenme": r["views"],
                     "ort_izlenme_yuzde": float(r["averageViewPercentage"]), "kalan_30sn": k30, "kalan_90sn": k90,
                     "v15_kurallari": fmt})
    st = stat([x["ort_izlenme_yuzde"] for x in rows], [float(x["izlenme"]) for x in rows])
    verdict, why = decide(rows, st)
    return {"donem": data.get("donem"), "hedef_yuzde": HEDEF_YUZDE, "ozet": st.__dict__, "karar": verdict,
            "gerekce": why, "videolar": rows, "notlar": notes}


def decide(rows: list[dict], st) -> tuple[str, str]:
    if st.n < EN_AZ_VIDEO:
        return VERI_YETERSIZ, (f"{st.n} olgun uzun video var ({OLGUNLUK_GUN}+ gün, {EN_AZ_IZLENME}+ izlenme); "
                               f"karar için en az {EN_AZ_VIDEO} gerekli.")
    if st.mean >= HEDEF_YUZDE:
        return "SÜRDÜR", f"Ortalama izlenme %{st.mean:.1f}, hedef %{HEDEF_YUZDE:.0f} tutuyor."
    with_curve = [r for r in rows if r["kalan_30sn"] and r["kalan_90sn"] is not None]
    if not with_curve:
        return "HEDEFİN ALTINDA", (f"Ortalama %{st.mean:.1f}. Eğri verisi yok; nerede kaybedildiği bilinmiyor "
                                   "(tutma.json bir sonraki haftalık raporla gelir).")
    k30 = sum(r["kalan_30sn"] for r in with_curve) / len(with_curve)
    ratio = sum(r["kalan_90sn"] / r["kalan_30sn"] for r in with_curve) / len(with_curve)
    if k30 < 0.5:
        return "AÇILIŞI DÜZELT", (f"Ortalama %{st.mean:.1f}; izleyicilerin yalnız %{100 * k30:.0f}'i 30. saniyeye "
                                  "ulaşıyor. Ana rakamı ilk 10 saniyeye alın, giriş cümlesini kısaltın.")
    if ratio < 0.6:
        return "90. SANİYEYİ DÜZELT", (f"Ortalama %{st.mean:.1f}; 30. saniyede kalanların %{100 * (1 - ratio):.0f}'i "
                                       "90. saniyeye kadar çıkıyor. 75–105 sn arasındaki yeniden kancayı güçlendirin.")
    return "ORTAYI DÜZELT", (f"Ortalama %{st.mean:.1f}; açılış ve 90. saniye tutuyor, kayıp ortada. Bölümleri "
                             "2 dakikanın altına indirin, her bölümü yeni bir rakamla açın.")


def render_markdown(res: dict) -> str:
    from .olcum import Stat
    st = Stat(**res["ozet"])
    lines = ["# Uzun video tutma (V15)", "", f"Dönem: {' – '.join(res['donem'] or ['?', '?'])}. "
             f"Hedef: ortalama izlenme ≥ %{res['hedef_yuzde']:.0f}.", "",
             f"**Karar: {res['karar']}** — {res['gerekce']}", "", f"Ortalama: {st.fmt()}", ""]
    lines += [f"- {n}" for n in res["notlar"]]
    if res["videolar"]:
        lines += ["", "| Video | Ort. izlenme | 30. sn'de kalan | 90. sn'de kalan | V15 kuralları |", "|---|---|---|---|---|"]
        for r in res["videolar"]:
            f = lambda v: "-" if v is None else f"%{100 * v:.0f}"  # noqa: E731
            rule = {True: "uyuyor", False: "uymuyor", None: "denetlenmedi"}[r["v15_kurallari"]]
            lines.append(f"| {r['baslik']} | %{r['ort_izlenme_yuzde']:.1f} | {f(r['kalan_30sn'])} | "
                         f"{f(r['kalan_90sn'])} | {rule} |")
    lines += ["", "Karar kuralı: docs/OLCUM-V14-V18.md §V15."]
    return "\n".join(lines) + "\n"


def write(res: dict, out_dir: Path) -> list[Path]:
    return write_pair(out_dir, "uzun-tutma", render_markdown(res), res)


def load_curves(report_dir: Path) -> dict | None:
    p = Path(report_dir) / "tutma.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


# ------------------------------------------------------------------ V19: render öncesi senaryo denetimi

WPM = 150.0          # long_speed 1.0'da dakikada ~150 kelime (FORMAT-V3 §6)
SHORT_HOOK_SN = 3.0  # Short başlığındaki rakam ilk ~3 saniyede


def _fmt_ts(x: float) -> str:
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round((x % 1) * 1000)) % 1000:03d}"


def estimated_srt(piece, speed: float = 1.0) -> str:
    """Senaryodan tahmini altyazı: her cümle, kelime sayısına göre ~150 kelime/dk × hız zamanına yerleştirilir."""
    wps = WPM * max(speed, 0.1) / 60
    t, out, n = 0.0, [], 0
    for seg in piece.segments:
        for sent in seg.sentences():
            dur = max(len(sent.split()) / wps, 0.5)
            n += 1
            out.append(f"{n}\n{_fmt_ts(t)} --> {_fmt_ts(t + dur)}\n{sent}\n")
            t += dur
    return "\n".join(out)


def check_script(project) -> list[dict]:
    """Render öncesi: uzun videoda V15 kuralları (tahmini zamanla), Short'larda başlık rakamı ilk ~3 sn'de."""
    out = []
    long = project.long
    if long is not None:
        speed = float(project.raw.get("long_speed", project.raw.get("speed", 1.0)))
        for r in check_srt(estimated_srt(long, speed), long.title):
            out.append({**r, "parca": long.id, "kural": r["kural"] + " (tahmini zaman)"})
    for sh in project.shorts:
        want = main_number(sh.title)
        if not want:
            continue
        srt = estimated_srt(sh, float(project.raw.get("speed", 1.0)))
        cues = [c for c in _cues(srt) if c[0] < SHORT_HOOK_SN]
        nums = [_norm_num(n) for c in cues for n in NUMBER.findall(c[2])]
        out.append({"parca": sh.id, "kural": f"Short başlığındaki {want} ilk ~{SHORT_HOOK_SN:.0f} sn'de",
                    "ok": want in nums, "ayrinti": ("tamam" if want in nums else
                                                    f"ilk cümlelerdeki rakamlar: {', '.join(nums) or '-'}")})
    return out


def script_gate_checks(g, project) -> None:
    for r in check_script(project):
        g.add("5. Format V3 — senaryo", f"V19 {r['parca']}: {r['kural']}", r["ok"], r["ayrinti"], warn_only=True)

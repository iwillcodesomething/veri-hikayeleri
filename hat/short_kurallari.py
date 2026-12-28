"""Short kuralları (27 Aralık 2026 izlenme incelemesi): senaryodan, render öncesi denetlenir.

1. **Kesin — olmayan bağlantıya söz yok.** Shorts açıklamasındaki ve yorumlarındaki adresler tıklanamaz
   (support.google.com/youtube/answer/13748639). Tıklanabilen tek yol "İlgili video" alanıdır; o da gelişmiş özellik
   ister (answer/14075157). Bu açılana kadar anlatım ve kapanış kartı "link below / full story below" diyemez.
2. **Deneme — kısa kapanış.** Kapanış cümlesi kısa; döngü başa çabuk döner.
3. **Deneme — cevaptan sonra uzatma yok.** Son cevaptan sonra gelen kelimelerin payı sınırlı.
4. **Deneme — kısa Short.** Toplam kelime sınırlı.
5. **Deneme — mekanizma yazılı.** Her Short `mechanism` alanında neyle tuttuğunu söyler; üç ve daha çok Short'lu
   projede hepsi aynı olmaz.
6. **Kesin — ilk karede soru (28.12).** Her Short'ta `hook_line` vardır: bir ya da iki satır, rakamsız, soru işaretiyle
   biter. Render bunu ilk kareden başlayarak yazar; ilk karenin dolu olduğunu kalite kapısı videodan ölçer
   (`ilk_kare_payi`). Yayındaki 17 Short'un 13'ü boş kareyle açılıyordu.
7. **Deneme — sorunun cevabı ikinci yarıda (28.12).** İlk payoff metnin en az yarısından sonra gelir. İkinci büyük
   kayıp 4–7. saniyede, ilk cümle cevabı verdiği anda oluyordu (eğrisi olan 8 Short'un 6'sı).

Eşikler, gözden geçirme tarihi ve istisna listesi: data/deney/short-kurallari.yaml.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import yaml

from . import config

AYAR = config.DATA_DIR / "deney" / "short-kurallari.yaml"
GRUP = "7. Short kuralları (27–28.12.2026)"
PARLAK = 150              # 0–255: bir pikselin "dolu" sayıldığı en yüksek kanal değeri
KANCA_EN_COK_HARF = 26    # dikey karede okunur boyutta sığan satır
# recognition: izleyici kendini görür; expectation: beklenti bozulur; scale: dev sayı insan ölçeğine iner;
# contest: iki taraf yarışır, izleyici taraf tutar ya da tahmin eder
MEKANIZMALAR = ("recognition", "expectation", "scale", "contest")
BAGLANTI_SOZU = re.compile(
    r"\blink(?:ed|s)?\b[^.?!]*\b(?:below|description|bio|comments?)\b|\b(?:story|video|sources?|details?)\b[^.?!]*\bbelow\b|"
    r"\bin the (?:description|comments)\b", re.I)


def ayar(path: Path = AYAR) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _kelime(seg) -> int:
    return len(seg.say.split())


def ilk_kare_payi(video) -> float:
    """Videonun ilk karesinde parlak (yazı, grafik, rakam) piksellerin payı. Boş koyu zemin 0'a yakındır."""
    import subprocess

    import numpy as np

    from .render import FFMPEG
    en, boy = 270, 480
    p = subprocess.run([FFMPEG, "-v", "error", "-i", str(video), "-frames:v", "1", "-vf", f"scale={en}:{boy}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    kare = np.frombuffer(p.stdout, dtype=np.uint8).reshape(boy, en, 3)
    return float((kare.max(axis=2) > PARLAK).mean())


def kanca_hatasi(hook) -> str:
    """hook_line kurala uymuyorsa nedeni; uyuyorsa boş metin."""
    satirlar = [hook] if isinstance(hook, str) else list(hook or [])
    if not satirlar:
        return "yok"
    if len(satirlar) > 2:
        return "en çok 2 satır"
    if not str(satirlar[-1]).rstrip().endswith("?"):
        return "soru işaretiyle bitmiyor"
    if any(re.search(r"\d", str(x)) for x in satirlar):
        return "rakam var (rakamlar yalnız doğrulanan metinde durur)"
    if max(len(str(x)) for x in satirlar) > KANCA_EN_COK_HARF:
        return f"satır {KANCA_EN_COK_HARF} harften uzun"
    return ""


def olc(piece) -> dict:
    """Bir Short'un kural ölçüleri. Cevap = son payoff bölümü, yoksa son turn."""
    segs = piece.segments
    toplam = sum(_kelime(s) for s in segs)
    cevap = [i for i, s in enumerate(segs) if s.role == "payoff"] or [i for i, s in enumerate(segs) if s.role == "turn"]
    sonra = sum(_kelime(s) for s in segs[cevap[-1] + 1:]) / toplam if cevap and toplam else None
    ilk = next((i for i, s in enumerate(segs) if s.role == "payoff"), None)
    once = sum(_kelime(s) for s in segs[:ilk]) / toplam if ilk is not None and toplam else None
    son = segs[-1]
    sozler = []
    for s in segs:
        ekran = " ".join(str(s.visual.get(k, "")) for k in ("text", "button")) if s.visual.get("type") == "endcard" else ""
        sozler += [f"{s.id}: {m.group(0)}" for t in (s.say, ekran) for m in BAGLANTI_SOZU.finditer(t)]
    return {"kelime": toplam, "cevap_sonrasi": sonra, "ilk_cevap": once, "kapanis_kelime": _kelime(son) if son.role == "close" else 0,
            "baglanti_sozu": sozler}


def denetle(g, project, a: dict | None = None, bugun: dt.date | None = None) -> None:
    """Kapıya ekler. Yalnız V2/V3 Short'ları; kurallardan önce üretilen projelerde hepsi uyarıdır."""
    if not (project.v2 and project.shorts):
        return
    a = a or ayar()
    eski = project.id in (a.get("onceki_projeler") or [])
    ham = {s.get("id"): s for s in project.raw.get("shorts", [])}
    for p in project.shorts:
        o = olc(p)
        if not a.get("ilgili_video_acik"):
            g.add(GRUP, f"{p.id}: tıklanamayan bağlantıya söz yok (kesin)", not o["baglanti_sozu"],
                  "; ".join(o["baglanti_sozu"]), warn_only=eski)
        g.add(GRUP, f"{p.id}: ≤ {a['en_cok_kelime']} kelime (deneme)", o["kelime"] <= a["en_cok_kelime"],
              f"{o['kelime']} kelime", warn_only=True)
        sinir = a["cevap_sonrasi_en_cok"]
        g.add(GRUP, f"{p.id}: cevaptan sonra en çok %{100 * sinir:.0f} (deneme)",
              o["cevap_sonrasi"] is not None and o["cevap_sonrasi"] <= sinir,
              "payoff ya da turn rolü yok" if o["cevap_sonrasi"] is None else f"%{100 * o['cevap_sonrasi']:.0f}",
              warn_only=True)
        g.add(GRUP, f"{p.id}: kapanış ≤ {a['kapanis_en_cok_kelime']} kelime (deneme)",
              o["kapanis_kelime"] <= a["kapanis_en_cok_kelime"], f"{o['kapanis_kelime']} kelime", warn_only=True)
        hata = kanca_hatasi(ham.get(p.id, {}).get("hook_line"))
        g.add(GRUP, f"{p.id}: ilk karede soru, hook_line (kesin)", not hata, hata, warn_only=eski)
        alt = a["ilk_cevap_en_az"]
        g.add(GRUP, f"{p.id}: cevap metnin %{100 * alt:.0f}'sinden önce verilmiyor (deneme)",
              o["ilk_cevap"] is not None and o["ilk_cevap"] >= alt,
              "payoff rolü yok" if o["ilk_cevap"] is None else f"%{100 * o['ilk_cevap']:.0f}", warn_only=True)
        m = ham.get(p.id, {}).get("mechanism")
        g.add(GRUP, f"{p.id}: mekanizma yazılı (deneme)", m in MEKANIZMALAR, str(m or "yok") + " (seçenekler: "
              + ", ".join(MEKANIZMALAR) + ")", warn_only=True)
    mek = [ham.get(p.id, {}).get("mechanism") for p in project.shorts]
    if len(mek) >= 3 and all(mek):
        g.add(GRUP, "Short'lar tek mekanizmaya yaslanmıyor (deneme)", len(set(mek)) >= 2, ", ".join(mek), warn_only=True)
    son = dt.date.fromisoformat(str(a["gozden_gecirme"]))
    if (bugun or dt.date.today()) > son:
        g.add(GRUP, "Deneme kuralları gözden geçirildi", False,
              f"tarih {son} geçti: sonuca göre kalsın, değişsin ya da silinsin; yeni tarih yazılsın", warn_only=True)

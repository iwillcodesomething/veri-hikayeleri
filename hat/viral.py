"""viral-ortak ve mizah-duygu becerilerini bir senaryonun metinlerine uygular (render öncesi, danışma amaçlı).

Beceriler gizli `iwillcodesomething/mizah-duygu` deposundadır ve bu açık depoya kopyalanmaz. Üretim oturumu
`python -m hat beceriler` ile depoyu çalışma anında `.beceriler/` (git'e girmez) ya da `HAT_BECERILER` altına alır.
Depo erişilemezse uyarı verilir ve üst veri kontrolü atlanır; üretim durmaz.

- Üst veri: viral-ortak'ın `scripts/puanla.py` aracı yalnız uzun videonun başlık, açıklama ve etiketlerine. Short
  başlıklarına uygulanmaz: beceri deposunun kendi sınamasında yayındaki 16 Short'un hepsine aynı puanı verdi.
- Short açılışı: `scripts/ilk3.py` aracı; süre ve bir önceki Short'un açılış türü ile kalma oranı (haftalık rapordan).
- Mekanizma: her Short senaryoda neyle tuttuğunu yazar (`mechanism`, hat/short_kurallari.py); burada listelenir.
- Anlatım: mizah-duygu'nun "gülmeyen anlatıcı" ilkesinden çıkan basit kontrol (abartılı satış dili, espri vaadi).

Kapı değildir; FORMAT-V3 kuralları (kalite ve özgünlük kapıları) her zaman önce gelir. Ayrıntı: docs/FORMAT-V3.md §9.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import config

DEPO = "https://github.com/iwillcodesomething/mizah-duygu"
KATEGORI = "Education"  # kanal kategorisi (Eğitim)
KELIME_SN = 2.7         # am_puck, hız 1,12: yayındaki Short'larda ortalama kelime/sn

SATIS_DILI = re.compile(
    r"\b(you won'?t believe|mind[- ]?blowing|blow your mind|will shock you|insane|crazy|hilarious|"
    r"you'?ll laugh|wait (?:for|till) (?:it|the end)|jaw[- ]?dropping|unbelievable)\b", re.I)


def kok() -> Path:
    """Gizli beceri deposunun çalışma anındaki klonu."""
    return Path(os.environ.get("HAT_BECERILER", config.ROOT / ".beceriler")) / "mizah-duygu"


def puanla_yolu() -> Path:
    return kok() / "skill" / "viral-ortak" / "scripts" / "puanla.py"


def getir() -> int:
    """Gizli depoyu (main) sığ klonlar ya da günceller. Erişim yoksa uyarı verir, 0 döner: üretim durmaz."""
    hedef = kok()
    if (hedef / ".git").is_dir():
        komut = ["git", "-C", str(hedef), "pull", "--ff-only", "--depth", "1", "origin", "main"]
    else:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        komut = ["git", "clone", "--depth", "1", DEPO, str(hedef)]
    r = subprocess.run(komut, capture_output=True, text=True)
    if r.returncode != 0 or not puanla_yolu().is_file():
        print("UYARI: mizah-duygu deposu alınamadı; beceriler bu üretimde uygulanmayacak, `hat viral` üst veri "
              "kontrolünü atlayacak. Claude oturumunda depoyu ekleyip yeniden dene.\n" + r.stderr.strip()[-400:])
        return 0
    sha = subprocess.run(["git", "-C", str(hedef), "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    print(f"Beceriler hazır: {hedef} @ {sha}")
    return 0


def puanla(baslik: str, aciklama: str = "", etiketler: list[str] | None = None,
           kategori: str = KATEGORI, platform: str = "youtube") -> dict | None:
    """viral-ortak puanlaması; beceri deposu yoksa None."""
    yol = puanla_yolu()
    if not yol.is_file():
        return None
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as fh:
        fh.write(aciklama)
        dosya = fh.name
    try:
        cikti = subprocess.run(
            [sys.executable, "-I", str(yol), "--platform", platform, "--kategori", kategori,
             "--baslik", baslik, "--aciklama-dosyasi", dosya, "--etiketler", ",".join(etiketler or []), "--json"],
            capture_output=True, text=True, check=True).stdout
    finally:
        Path(dosya).unlink(missing_ok=True)
    return json.loads(cikti)


def ilk3_yolu() -> Path:
    return kok() / "skill" / "viral-ortak" / "scripts" / "ilk3.py"


def onceki_shortlar(rapor_dizini: Path | None, en_cok: int = 3) -> list[tuple[str, str]]:
    """Son yayımlanan Short'lar, en yenisi önce: (açılış görseli, iyi | zayif | bilinmiyor). Rapor yoksa boş."""
    from .olcum import load_report
    from .yayin.rapor import KALMA_EN_AZ, KALMA_ZAYIF, kalma
    from .yayin.tutma import _title_key, project_index
    if not rapor_dizini:
        return []
    try:
        data = load_report(Path(rapor_dizini))
    except (FileNotFoundError, OSError):
        return []
    idx = project_index(config.PROJECTS_DIR)
    out = []
    shorts = [v for v in data.get("videolar", []) if v.get("tur") == "short" and v.get("gizlilik") == "public"]
    for v in sorted(shorts, key=lambda v: v.get("yayin", ""), reverse=True):
        hit = idx.get(_title_key(v["baslik"]))
        if not hit or not hit[2]:
            continue
        k = kalma(v) if float(v.get("views") or 0) >= KALMA_EN_AZ else None
        out.append(((hit[2][0].get("visual") or {}).get("type", "?"),
                    "bilinmiyor" if k is None else "zayif" if k < KALMA_ZAYIF else "iyi"))
    return out[:en_cok]


def ilk3(piece, onceki: list[tuple[str, str]]) -> list[dict] | None:
    """viral-ortak ilk saniye ve art arda tekrar denetimi; araç yoksa None."""
    yol = ilk3_yolu()
    if not yol.is_file():
        return None
    sure = sum(len(s.say.split()) for s in piece.segments) / KELIME_SN
    komut = [sys.executable, "-I", str(yol), "--sure", f"{sure:.0f}", "--bicim", piece.segments[0].visual["type"], "--json"]
    for bicim, durum in onceki:
        komut += ["--onceki", f"{bicim}:{durum}"]
    r = subprocess.run(komut, capture_output=True, text=True)
    return json.loads(r.stdout)["kontroller"] if r.returncode == 0 else None


def _aciklama(project, piece) -> str:
    """Yayın paketindeki açıklama (bölüm zamanları 0 yerine geçer); veri manifesti yoksa yalnız senaryodaki metin."""
    try:
        from .package import description
        chs = [(0.0, seg.chapter) for seg in piece.segments if getattr(seg, "chapter", "")]
        return description(project, piece, chs)
    except Exception:  # noqa: BLE001 - manifest/kaynak eksikse yine de kontrol çalışsın
        return piece.description or project.raw.get("description", "")


def satis_dili(project) -> list[str]:
    bulunan = []
    for piece in project.pieces():
        metinler = [("başlık", piece.title)] + [(seg.id, seg.say) for seg in piece.segments]
        for yer, metin in metinler:
            for m in SATIS_DILI.finditer(metin or ""):
                bulunan.append(f"{piece.id} / {yer}: \"{m.group(0)}\"")
    return bulunan


def rapor(project, onceki: list[tuple[str, str]] | None = None) -> str:
    satirlar = [f"# Viral ve anlatım kontrolü: {project.id}", "",
                "Danışma amaçlıdır, kapı değildir. FORMAT-V3 kuralları önce gelir (docs/FORMAT-V3.md §9).", ""]
    tags = [str(t) for t in project.raw.get("tags", [])]
    if not puanla_yolu().is_file():
        satirlar += ["⚠️ mizah-duygu beceri deposu yok (`python -m hat beceriler`); üst veri kontrolü atlandı.", ""]
    else:
        if project.long is not None:
            p = project.long
            sonuc = puanla(p.title, _aciklama(project, p), tags)
            satirlar += [f"## Uzun video: {p.title}", ""]
            for k in sonuc["kontroller"]:
                satirlar.append(f"- [{k['duzey']}] {k['ad']}: **{k['durum']}**. {k['kanit']}"
                                + (f" Öneri: {k['oneri']}" if k["oneri"] else ""))
            satirlar += ["", sonuc["uyari"], ""]
    if project.shorts:
        satirlar += ["## Short açılışı ve mekanizması", ""]
        ham = {x.get("id"): x for x in project.raw.get("shorts", [])}
        zincir = list(onceki or [])
        for p in project.shorts:
            satirlar.append(f"- {p.id}: açılış `{p.segments[0].visual['type']}`, mekanizma "
                            f"`{ham.get(p.id, {}).get('mechanism', 'yazılmamış')}`")
            for k in ilk3(p, zincir) or []:
                if k["durum"] == "dikkat":
                    satirlar.append(f"  - ⚠️ {k['ozellik']}: {k['metin']}")
            zincir.insert(0, (p.segments[0].visual["type"], "bilinmiyor"))
        if not onceki:
            satirlar.append("- Önceki Short'ların kalma oranı bilinmiyor (`--rapor <raporlar klasörü>` ile verilir); "
                            "art arda tekrar denetlenmedi.")
        satirlar.append("")
    satirlar += ["## Anlatım dili (gülmeyen anlatıcı)", ""]
    bulunan = satis_dili(project)
    satirlar += ([f"- ⚠️ {b}" for b in bulunan] + ["", "Bunları rakamın kendisini söyleyen düz bir cümleyle değiştir."]
                 if bulunan else ["- Satış dili yok."])
    return "\n".join(satirlar) + "\n"


def calistir(proje: str, rapor_dizini: str | None = None) -> int:
    from .script import load_project
    project = load_project(proje)
    metin = rapor(project, onceki_shortlar(Path(rapor_dizini) if rapor_dizini else None))
    hedef = config.BUILD_DIR / project.id / "viral-kontrol.md"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(metin, encoding="utf-8")
    print(metin)
    print(f"Yazıldı: {hedef}")
    return 0

"""viral-ortak ve mizah-duygu becerilerini bir senaryonun metinlerine uygular (render öncesi, danışma amaçlı).

Beceriler gizli `iwillcodesomething/mizah-duygu` deposundadır ve bu açık depoya kopyalanmaz. Üretim oturumu
`python -m hat beceriler` ile depoyu çalışma anında `.beceriler/` (git'e girmez) ya da `HAT_BECERILER` altına alır.
Depo erişilemezse uyarı verilir ve üst veri kontrolü atlanır; üretim durmaz.

- Üst veri: viral-ortak'ın `scripts/puanla.py` aracı uzun videonun başlık, açıklama ve etiketlerine; Short
  başlıklarına yalnız yol gösterici olarak.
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


def rapor(project) -> str:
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
            satirlar += ["## Short başlıkları (yol gösterici)", ""]
            for p in project.shorts:
                if not p.title:
                    continue
                sonuc = puanla(p.title)
                dikkat = [k["ad"] for k in sonuc["kontroller"] if k["durum"] in ("dikkat", "geliştirilebilir")
                          and k["ozellik"] not in ("aciklama_karakter", "etiket_sayisi")]
                satirlar.append(f"- {p.id}: {p.title}" + (f" (bak: {', '.join(dikkat)})" if dikkat else " (uygun)"))
            satirlar.append("")
    satirlar += ["## Anlatım dili (gülmeyen anlatıcı)", ""]
    bulunan = satis_dili(project)
    satirlar += ([f"- ⚠️ {b}" for b in bulunan] + ["", "Bunları rakamın kendisini söyleyen düz bir cümleyle değiştir."]
                 if bulunan else ["- Satış dili yok."])
    return "\n".join(satirlar) + "\n"


def calistir(proje: str) -> int:
    from .script import load_project
    project = load_project(proje)
    metin = rapor(project)
    hedef = config.BUILD_DIR / project.id / "viral-kontrol.md"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(metin, encoding="utf-8")
    print(metin)
    print(f"Yazıldı: {hedef}")
    return 0

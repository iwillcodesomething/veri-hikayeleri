"""Ready-to-upload package: video, title, description, tags, chapters,
subtitles, thumbnails, sources, AI-disclosure note and quality report."""
from __future__ import annotations

import datetime as _dt
import shutil
import zipfile
from pathlib import Path

from . import data
from .quality import disclosure_decision


def mmss(sec: float) -> str:
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters(piece, timings) -> list[tuple[float, str]]:
    out = []
    for seg, tm in zip(piece.segments, timings):
        if seg.chapter:
            out.append((0.0 if not out else tm.start, seg.chapter))
    if out and out[0][0] != 0:
        out.insert(0, (0.0, "Intro"))
    return out


def sources_block(project) -> str:
    from .data import load_manifest, load_sources
    src = load_sources()
    man = load_manifest()["files"]
    lines = []
    for ds in project.datasets:
        s = src[ds]
        dates = sorted(v["fetched_at"][:10] for v in man.values() if v["dataset"] == ds)
        lines.append(f"- {s['credit']}. {s['title']}. {s['homepage']} (licence: {s['license']}; downloaded {dates[-1] if dates else '-'})")
    return "\n".join(lines)


def description(project, piece, chs) -> str:
    parts = [piece.description.strip() or project.raw.get("description", "").strip()]
    if chs:
        parts.append("Chapters\n" + "\n".join(f"{mmss(t)} {name}" for t, name in chs))
    parts.append("Sources (every number in this video comes from these open datasets; figures are rounded)\n"
                 + sources_block(project))
    parts.append("How this video was made: the script was written with AI assistance and checked line by line "
                 "against the data above; the narration is a synthetic voice (Kokoro TTS); all charts are generated "
                 "with code from the open data. No footage, music or images from other creators are used.")
    from .brand import channel
    ch = channel()
    parts.append(f"{ch['name']}: {ch['tagline'].lower()}. A new data story every week.")
    tags = project.raw.get("hashtags")
    if tags:
        parts.append(" ".join(tags))
    return "\n\n".join(p for p in parts if p) + "\n"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


UPLOAD_GUIDE = """# Yükleme rehberi: {title}

Tahmini süre: 3–5 dk (uzun video) + 1–2 dk (her Short). Hepsi YouTube Studio'da, sizin hesabınızda.

## Uzun video (`01-uzun-video/`)
1. Studio → **Oluştur → Video yükle** → `video.mp4`.
2. **Başlık:** `baslik.txt` içindeki ilk satır (alternatifler altta).
3. **Açıklama:** `aciklama.txt` dosyasının tamamını yapıştırın (bölümler ve kaynaklar içinde).
4. **Küçük resim:** `kucuk-resim-A.png` önerim; B ve C alternatif. (Studio'da "Test & compare" varsa üçünü birden yükleyin.)
5. **Etiketler:** "Daha fazla göster" → Etiketler → `etiketler.txt`.
6. **Kitle:** "Hayır, çocuklar için yapılmadı".
7. **Değiştirilmiş veya yapay içerik:** {disclosure_short}
8. **Altyazı:** Altyazılar → Dosya yükle → "Zamanlamalı" → `altyazi.en.srt` (dil: İngilizce).
9. **Video öğeleri:** Bitiş ekranı → son 20 saniyede iki boş kutu var; "Video" + "Abone ol" öğelerini oraya koyun.
10. Dil: İngilizce. Kategori: Eğitim. Yayın zamanı: ABD akşamı (TR saati 02:00–04:00) için zamanlayın.
11. İsterseniz Studio düzenleyicide **Ses → YouTube Ses Kitaplığı**'ndan sakin bir müzik ekleyin (ses −25 dB civarı; anlatımı bastırmasın).

## Shorts (`02-shorts/`)
Her klasör için: Studio'dan dikey videoyu yükleyin → başlık `baslik.txt` → açıklama `aciklama.txt` →
"İlgili video" alanında uzun videoyu seçin (uzun video yayınlandıktan sonra). Altyazılar videoya gömülü;
`altyazi.en.srt` isteğe bağlı.

## Kontrol
`kalite-raporu.md` ve `dogrulama.md` yayından önce geçti. `onizleme-kareler.jpg` her bölümden bir kare gösterir.
"""


def build_package(project, built: dict, out_dir: Path, gate_md: str, check_md: str) -> Path:
    pkg = out_dir / f"paket-{project.id}"
    if pkg.exists():
        shutil.rmtree(pkg)
    longd = pkg / "01-uzun-video"
    longd.mkdir(parents=True)
    shutil.copy(built["long"]["path"], longd / "video.mp4")
    write_text(longd / "altyazi.en.srt", built["long"]["srt"])
    titles = [project.long.title] + [t for t in project.raw.get("title_options", []) if t != project.long.title]
    write_text(longd / "baslik.txt", titles[0] + "\n\n# Alternatifler\n" + "\n".join(titles[1:]) + "\n")
    write_text(longd / "aciklama.txt", description(project, project.long, built["chapters"]))
    write_text(longd / "etiketler.txt", ", ".join(project.raw.get("tags", [])) + "\n")
    for th in built["thumbs"]:
        shutil.copy(th, longd / th.name)
    for sh in built["shorts"]:
        d = pkg / "02-shorts" / sh["id"]
        d.mkdir(parents=True)
        shutil.copy(sh["path"], d / "video.mp4")
        write_text(d / "altyazi.en.srt", sh["srt"])
        piece = next(p for p in project.shorts if p.id == sh["id"])
        write_text(d / "baslik.txt", piece.title + "\n")
        write_text(d / "aciklama.txt", description(project, piece, []))
    need, decision = disclosure_decision(project)
    write_text(pkg / "yapay-zeka-bildirimi.md", f"# Yapay zekâ içeriği bildirimi\n\n{decision}\n\n"
               "Dayanak: YouTube Yardım, 'Disclosing use of altered or synthetic content'. Gerçekçi görünen "
               "sentetik insan, gerçek kişinin sesi/yüzü veya değiştirilmiş gerçek olay yoksa işaret gerekmez. "
               "Yine de açıklama metninde yapay zekâ kullanımı dürüstçe yazılı.\n")
    write_text(pkg / "kalite-raporu.md", gate_md)
    write_text(pkg / "dogrulama.md", "# Rakam doğrulama\n\n" + check_md + "\n")
    write_text(pkg / "kaynaklar.md", "# Kaynaklar\n\n" + sources_block(project) + "\n")
    write_text(pkg / "YUKLEME.md", UPLOAD_GUIDE.format(title=project.long.title,
               disclosure_short="**Evet** seçin." if need else "**Hayır** seçin (gerekçe `yapay-zeka-bildirimi.md`)."))
    if built.get("contact"):
        shutil.copy(built["contact"], pkg / "onizleme-kareler.jpg")
    write_text(pkg / "OLUSTURMA.txt", f"Üretim: {_dt.datetime.now(_dt.timezone.utc):%Y-%m-%d %H:%M} UTC\n")
    zpath = out_dir / f"paket-{project.id}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as z:
        for f in sorted(pkg.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(out_dir))
    return zpath

"""Yayın paketini okur, YouTube kurallarına göre denetler ve yayın takvimini kurar.

Paket bir klasördür; her video için bir `<anahtar>-yukleme-metni.txt` vardır
(BAŞLIK / YEDEK BAŞLIKLAR / AÇIKLAMA / ETİKETLER bölümleri). Hem `build/<id>/`
çıktısı hem de sohbete teslim edilen klasör düzeni tanınır:

    uzun-video.mp4  uzun-video-kucuk-resim.png  uzun-video-altyazi.en.srt  uzun-video-yukleme-metni.txt
    short-1-peak.mp4  short-1-peak-kapak.png  short-1-peak-altyazi.en.srt  short-1-peak-yukleme-metni.txt
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

TEXT_SUFFIX = "-yukleme-metni.txt"
HEADINGS = {"BAŞLIK": "title", "YEDEK BAŞLIKLAR": "alt_titles", "AÇIKLAMA": "description", "ETİKETLER": "tags"}
ISTANBUL = dt.timezone(dt.timedelta(hours=3), "TRT")  # Türkiye 2016'dan beri yaz saati uygulamıyor

TITLE_MAX = 100
DESCRIPTION_MAX = 5000
TAGS_MAX = 500
THUMB_MAX = 50 * 1024 * 1024
CAPTION_MAX = 20 * 1024 * 1024
SHORT_MAX_SEC = 180

CATEGORY_EDUCATION = "27"
CATEGORY_COMEDY = "23"
SETTINGS_FILE = "paket-ayar.json"  # isteğe bağlı: {"dil": "tr", "kategori": "23", "kanal": "global"}; yoksa en + Eğitim + ana
CATEGORIES = {"egitim": CATEGORY_EDUCATION, "komedi": CATEGORY_COMEDY, "eglence": "24", "insanlar": "22"}
SRT_TIME = re.compile(r"\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}")


@dataclass
class Item:
    key: str
    kind: str  # "long" | "short"
    video: Path | None
    thumb: Path | None
    srt: Path | None
    title: str
    alt_titles: list[str]
    description: str
    tags: list[str]
    info: dict = field(default_factory=dict)  # ffprobe: süre, en, boy
    extra_srts: dict = field(default_factory=dict)     # V5: dil → çeviri altyazısı (<anahtar>-altyazi.<dil>.srt)
    localizations: dict = field(default_factory=dict)  # V5: dil → {title, description} (<anahtar>-yerel.json)
    lang: str = "en"                    # video dili: defaultLanguage, defaultAudioLanguage, ana altyazı
    category: str = CATEGORY_EDUCATION  # YouTube kategori kimliği
    kanal: str = "ana"                  # hangi kanala (google.KANAL_TOKENLARI)


@dataclass
class Entry:
    item: Item
    privacy: str
    publish_at: dt.datetime | None  # UTC


# ---------------------------------------------------------------- okuma

def parse_upload_text(text: str) -> dict:
    sec: dict[str, list[str]] = {}
    cur = None
    for line in text.splitlines():
        if line.strip() in HEADINGS:
            cur = HEADINGS[line.strip()]
            sec[cur] = []
            continue
        if cur:
            sec[cur].append(line)
    title = "\n".join(sec.get("title", [])).strip()
    alts = [ln.strip() for ln in sec.get("alt_titles", []) if ln.strip()]
    desc = "\n".join(sec.get("description", [])).strip()
    tags = [t.strip() for t in " ".join(sec.get("tags", [])).split(",") if t.strip()]
    return {"title": title, "alt_titles": alts, "description": desc, "tags": tags}


def _first(paths) -> Path | None:
    for p in paths:
        if p and p.is_file():
            return p
    return None


def probe(path: Path) -> dict:
    """ffprobe varsa süre ve boyut; yoksa boş sözlük (denetim o adımı atlar)."""
    if not shutil.which("ffprobe"):
        return {}
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=60, check=True).stdout
        d = json.loads(out)
        st = (d.get("streams") or [{}])[0]
        return {"duration": float(d.get("format", {}).get("duration", 0)), "width": int(st.get("width", 0)),
                "height": int(st.get("height", 0))}
    except (subprocess.SubprocessError, ValueError, OSError):
        return {}


def read_settings(folder: Path) -> tuple[str, str, str]:
    """Paket dili, kategorisi ve kanalı (paket-ayar.json). Geçersiz değer hata verir; dosya yoksa en + Eğitim + ana."""
    from ..diller import LANGS
    from .google import KANAL_TOKENLARI
    f = Path(folder) / SETTINGS_FILE
    if not f.is_file():
        return "en", CATEGORY_EDUCATION, "ana"
    d = json.loads(f.read_text(encoding="utf-8"))
    lang = str(d.get("dil") or "en").strip()
    if lang != "en" and lang not in LANGS:
        raise ValueError(f"{SETTINGS_FILE}: desteklenmeyen dil {lang!r} (en ya da {', '.join(sorted(LANGS))})")
    cat = str(d.get("kategori") or CATEGORY_EDUCATION).strip().lower()
    cat = CATEGORIES.get(cat, cat)
    if not cat.isdigit():
        raise ValueError(f"{SETTINGS_FILE}: kategori sayı ya da {', '.join(CATEGORIES)} olmalı, {cat!r} değil")
    kanal = str(d.get("kanal") or "ana").strip()
    if kanal not in KANAL_TOKENLARI:
        raise ValueError(f"{SETTINGS_FILE}: bilinmeyen kanal {kanal!r} ({', '.join(KANAL_TOKENLARI)})")
    return lang, cat, kanal


def discover(folder: Path, use_probe: bool = True) -> list[Item]:
    folder = Path(folder)
    lang, category, kanal = read_settings(folder)
    items = []
    for txt in sorted(folder.glob("*" + TEXT_SUFFIX)):
        key = txt.name[: -len(TEXT_SUFFIX)]
        kind = "short" if key.startswith("short") else "long"
        meta = parse_upload_text(txt.read_text(encoding="utf-8"))
        cands = [folder / f"{key}.mp4", folder / "render" / f"{key}.mp4"]
        if kind == "long":
            render = folder / "render"
            longs = [p for p in sorted(render.glob("*.mp4")) if not p.name.startswith("short")] if render.is_dir() else []
            if len(longs) == 1:
                cands.append(longs[0])
        thumbs = [folder / f"{key}-{n}.{e}" for n in ("kucuk-resim", "kapak") for e in ("png", "jpg", "jpeg")]
        if kind == "long":
            thumbs += [folder / "kucuk-resim.png", folder / "kucuk-resim.jpg"]
        video = _first(cands)
        item = Item(key=key, kind=kind, video=video, thumb=_first(thumbs),
                    srt=_first([folder / f"{key}-altyazi.{lang}.srt", folder / f"{key}.srt"]), **meta,
                    lang=lang, category=category, kanal=kanal)
        for extra in sorted(folder.glob(f"{key}-altyazi.*.srt")):
            lg = extra.name[len(key) + len("-altyazi."):-len(".srt")]
            if lg and lg != lang and re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", lg):
                item.extra_srts[lg] = extra
        loc = folder / f"{key}-yerel.json"
        if loc.is_file():
            item.localizations = json.loads(loc.read_text(encoding="utf-8"))
        if video and use_probe:
            item.info = probe(video)
        items.append(item)
    # uzun video önce yüklenir: kimliği Short açıklamalarına bağlantı olarak eklenir
    items.sort(key=lambda i: (i.kind != "long", i.key))
    return items


# ---------------------------------------------------------------- denetim

def tags_length(tags: list[str]) -> int:
    """YouTube'un sayımı: virgüller sayılır, boşluk içeren etiket iki tırnak karakteri ekler."""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)


def fit_tags(tags: list[str]) -> tuple[list[str], list[str]]:
    keep, dropped = [], []
    for t in tags:
        if len(t) > 100 or len(t) < 2:
            dropped.append(t)
        elif tags_length(keep + [t]) <= TAGS_MAX:
            keep.append(t)
        else:
            dropped.append(t)
    return keep, dropped


def validate(items: list[Item]) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    if not items:
        errors.append("Klasörde '*-yukleme-metni.txt' yok; paket bulunamadı.")
    titles = set()
    for it in items:
        p = f"[{it.key}]"
        if not it.video:
            errors.append(f"{p} video dosyası yok ({it.key}.mp4)")
        if not it.title:
            errors.append(f"{p} BAŞLIK boş")
        if len(it.title) > TITLE_MAX:
            errors.append(f"{p} başlık {len(it.title)} karakter (sınır {TITLE_MAX})")
        if it.title in titles:
            errors.append(f"{p} aynı başlık iki kez kullanılmış")
        titles.add(it.title)
        for name, val in (("başlık", it.title), ("açıklama", it.description)):
            if "<" in val or ">" in val:
                errors.append(f"{p} {name} '<' ya da '>' içeriyor (YouTube kabul etmez)")
        if not it.description:
            warnings.append(f"{p} açıklama boş")
        if len(it.description) > DESCRIPTION_MAX - 200:  # Short'lara bağlantı satırı için pay
            errors.append(f"{p} açıklama {len(it.description)} karakter (sınır {DESCRIPTION_MAX}, 200 karakter pay)")
        keep, dropped = fit_tags(it.tags)
        if dropped:
            warnings.append(f"{p} {len(dropped)} etiket 500 karakter sınırı için atılacak: {', '.join(dropped)}")
        if not it.thumb:
            warnings.append(f"{p} küçük resim yok; YouTube kendi karesini seçer")
        elif it.thumb.stat().st_size > THUMB_MAX:
            errors.append(f"{p} küçük resim 50 MB'den büyük")
        if not it.srt:
            warnings.append(f"{p} altyazı (.srt) yok")
        else:
            srt = it.srt.read_text(encoding="utf-8", errors="replace")
            if not SRT_TIME.search(srt):
                errors.append(f"{p} altyazı dosyasında zaman satırı yok")
            if it.srt.stat().st_size > CAPTION_MAX:
                errors.append(f"{p} altyazı 20 MB'den büyük")
        for lang, path in it.extra_srts.items():
            if not SRT_TIME.search(path.read_text(encoding="utf-8", errors="replace")):
                errors.append(f"{p} {lang} altyazısında zaman satırı yok")
        for lang, loc in it.localizations.items():
            t = loc.get("title", "")
            if not t or len(t) > TITLE_MAX or "<" in t or ">" in t:
                errors.append(f"{p} {lang} yerel başlığı boş, {TITLE_MAX} karakterden uzun ya da '<'/'>' içeriyor")
        if it.info:
            w, h, d = it.info.get("width", 0), it.info.get("height", 0), it.info.get("duration", 0)
            if it.kind == "short" and (h <= w or d > SHORT_MAX_SEC):
                errors.append(f"{p} Short dikey ve en çok {SHORT_MAX_SEC} sn olmalı ({w}x{h}, {d:.0f} sn)")
            if it.kind == "long" and h > w:
                errors.append(f"{p} uzun video yatay olmalı ({w}x{h})")
        elif it.video:
            warnings.append(f"{p} ffprobe yok; süre ve yön denetlenmedi")
    return errors, warnings


# ---------------------------------------------------------------- takvim

def parse_time(text: str) -> dt.datetime:
    """'2026-12-23T02:00' (İstanbul saati) ya da saat dilimli ISO zamanı → UTC."""
    t = dt.datetime.fromisoformat(text.strip().replace("Z", "+00:00").replace(" ", "T"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=ISTANBUL)
    return t.astimezone(dt.timezone.utc)


def schedule(items: list[Item], start: dt.datetime | None, plan: str = "v2", privacy: str | None = None,
             gap_hours: float = 24.0) -> list[Entry]:
    """Yayın takvimi.

    v3 (docs/FORMAT-V3.md §2): uzun video başlangıçta, Short'lar sonraki günlere birer birer (her Short
    yayınlandığında uzun videonun bağlantısı çalışır).
    v2 (docs/FORMAT-V2.md §9): ilk Short başlangıçta (kanca testi), uzun video 48 saat sonra,
    kalan Short'lar uzun videodan sonraki günlere birer birer.
    birlikte: hepsi aynı anda.
    Zaman verilirse video 'private' yüklenir ve YouTube onu `publishAt` anında herkese açar.
    """
    longs = [i for i in items if i.kind == "long"]
    shorts = [i for i in items if i.kind == "short"]
    when: dict[str, dt.datetime | None] = {}
    if start is None:
        when = {i.key: None for i in items}
    elif plan == "birlikte":
        when = {i.key: start for i in items}
    elif plan == "v3":
        gap = dt.timedelta(hours=gap_hours)
        t = start
        for i in longs:
            when[i.key] = t
        for n, s in enumerate(shorts, 1 if longs else 0):
            when[s.key] = start + n * gap
    elif plan == "v2":
        gap = dt.timedelta(hours=gap_hours)
        if shorts and longs:
            when[shorts[0].key] = start
            t_long = start + 2 * gap
            for i in longs:
                when[i.key] = t_long
            for n, s in enumerate(shorts[1:], 1):
                when[s.key] = t_long + n * gap
        else:
            for n, i in enumerate(longs + shorts):
                when[i.key] = start + n * gap
    else:
        raise ValueError(f"bilinmeyen takvim: {plan}")
    out = []
    for i in items:
        t = when[i.key]
        out.append(Entry(i, "private" if t else (privacy or "private"), t))
    return out


def video_body(item: Item, entry: Entry, synthetic: bool = False, long_video_id: str | None = None) -> dict:
    desc = item.description
    if item.kind == "short" and long_video_id:
        first, _, rest = desc.partition("\n\n")
        label = {"tr": "Videonun tamamı"}.get(item.lang, "Full story")
        desc = f"{first}\n\n{label}: https://youtu.be/{long_video_id}" + (f"\n\n{rest}" if rest else "")
    tags, _ = fit_tags(item.tags)
    status = {
        "privacyStatus": entry.privacy,
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": bool(synthetic),
        "embeddable": True,
        "license": "youtube",
    }
    if entry.publish_at:
        status["publishAt"] = entry.publish_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    body = {
        "snippet": {
            "title": item.title,
            "description": desc[:DESCRIPTION_MAX],
            "tags": tags,
            "categoryId": item.category,
            "defaultLanguage": item.lang,
            "defaultAudioLanguage": item.lang,
        },
        "status": status,
    }
    if item.localizations:
        body["localizations"] = localized(item.localizations, body["snippet"]["description"])
    return body


def localized(locs: dict, en_description: str) -> dict:
    """V5: yerel başlık + yerel açıklama; altına İngilizce açıklama (bölümler, kaynaklar, yöntem) eklenir."""
    out = {}
    for lang, loc in locs.items():
        desc = (loc.get("description") or "").strip()
        full = f"{desc}\n\n—\n\n{en_description}" if desc else en_description
        out[lang] = {"title": loc["title"][:TITLE_MAX], "description": full[:DESCRIPTION_MAX]}
    return out


def upload_parts(body: dict) -> str:
    return "snippet,status" + (",localizations" if body.get("localizations") else "")


def describe_plan(entries: list[Entry]) -> str:
    lines = []
    for e in entries:
        it = e.item
        when = (e.publish_at.astimezone(ISTANBUL).strftime("%d.%m.%Y %H:%M") + " TR") if e.publish_at else "zamanlama yok"
        size = f"{it.video.stat().st_size / 1e6:.1f} MB" if it.video else "VİDEO YOK"
        dur = f", {it.info['duration']:.0f} sn" if it.info.get("duration") else ""
        lines.append(f"- {it.key} ({'uzun' if it.kind == 'long' else 'Short'}{dur}, {size}): \"{it.title}\" "
                     f"→ {e.privacy}, {when}; küçük resim: {it.thumb.name if it.thumb else '-'}; "
                     f"altyazı: {it.srt.name if it.srt else '-'}"
                     + (f" + {', '.join(sorted(it.extra_srts))}" if it.extra_srts else "")
                     + (f"; yerel başlık: {', '.join(sorted(it.localizations))}" if it.localizations else ""))
    return "\n".join(lines)

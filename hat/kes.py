"""V9: uzun videodan 5–6 Short kesme ve haftalık yayın planı.

Seçim (senaryodan, render gerekmez): rakamla ya da soruyla açılan bir bölümden başlayıp ardışık bölümlerle 25–55 sn'lik
parçalar kurulur; en az 2 rakam içermeli, var olan Short'larla aynı açılışta olmamalı, mümkünse her bölüm başlığından bir
tane. Kesim (ffmpeg): yatay video 1080×1920'nin ortasına, arka planda kendisinin bulanık hali; üstte kanca cümlesi,
altta altyazı (ASS), son 3 sn "Full story: link below". Ses ve görüntü uzun videodan aynen gelir (yeniden anlatım yok).

Çıktı paket klasörüne `short-k<n>-<kısa ad>.mp4`, `…-kapak.png`, `…-altyazi.en.srt`, `…-yukleme-metni.txt` olarak yazılır;
yayın aracı bunları kendisi tanır. `haftalik-plan.md` aynı klasöre yazılır: tarihler ve Ekrem'in onayıyla çalıştırılacak
tek `hat yayinla` komutu. Hiçbir şey yüklenmez ya da zamanlanmaz.
"""
from __future__ import annotations

import difflib
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .yayin.tutma import Span, _srt_cues, timeline_from_segments

MIN_SEC, MAX_SEC, TARGET_MAX = 18.0, 55.0, 59.0
CLIP_ROLES_BONUS = {"hook", "turn", "payoff", "take"}
SKIP_ROLES = {"close", "intro"}
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
# Kanca cümlesi tek başına anlaşılmalı: önceki cümleye gönderme yapan açılışlar puan kaybeder.
CONTEXT_REF = re.compile(r"^(so|then|and|but|that|this|these|those|it|they)\b|\b(that line|this one|the same|"
                         r"from our last video|as we saw)\b", re.I)
GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
ACCENT_BGR = "&H0027B6FF"   # #ffb627 (kanal vurgu rengi), ASS BGR sırası


@dataclass
class Clip:
    start: float
    end: float
    segments: list[str]
    chapter: str
    hook: str
    text: str
    score: float

    @property
    def duration(self) -> float:
        return self.end - self.start


def _first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s+", text.strip())[0]


def _has_num(s: str) -> bool:
    return bool(re.search(r"\d", s))


def candidates(spans: list[Span]) -> list[Clip]:
    out = []
    for i, sp in enumerate(spans):
        first = _first_sentence(sp.text)
        if sp.role in SKIP_ROLES or not (_has_num(first) or first.endswith("?")):
            continue
        j = i
        while j + 1 < len(spans) and spans[j + 1].end - sp.start <= MAX_SEC and spans[j + 1].role not in SKIP_ROLES:
            nxt = spans[j + 1]
            if nxt.chapter != sp.chapter and spans[j].end - sp.start >= MIN_SEC:
                break
            j += 1
            if spans[j].end - sp.start >= 25:
                break
        dur = spans[j].end - sp.start
        if dur < MIN_SEC or dur > MAX_SEC:
            continue
        text = " ".join(s.text for s in spans[i:j + 1])
        nums = len(re.findall(r"\d[\d,.]*", text))
        if nums < 2:
            continue
        score = 3 * _has_num(first) + 1 * first.endswith("?") + 2 * (sp.role in CLIP_ROLES_BONUS) \
            + 2 * (25 <= dur <= 50) + min(nums, 6) * 0.3 - 4 * bool(CONTEXT_REF.search(first))
        out.append(Clip(sp.start, spans[j].end, [s.segment for s in spans[i:j + 1]], sp.chapter, first, text, score))
    return out


def pick(cands: list[Clip], existing_texts: list[str], n: int = 6) -> list[Clip]:
    def dup(c: Clip) -> bool:
        return any(difflib.SequenceMatcher(None, c.hook.lower(), t.lower()).ratio() > 0.6
                   for t in existing_texts for t in re.split(r"(?<=[.!?])\s+", t))
    pool = sorted((c for c in cands if not dup(c)), key=lambda c: -c.score)
    chosen: list[Clip] = []
    for pass_ in (0, 1):                 # önce her bölüm başlığından bir tane, sonra kalanlar
        for c in pool:
            if len(chosen) >= n:
                break
            if any(not (c.end <= x.start or c.start >= x.end) for x in chosen):
                continue
            if pass_ == 0 and any(x.chapter == c.chapter for x in chosen):
                continue
            if c not in chosen:
                chosen.append(c)
    return sorted(chosen, key=lambda c: c.start)


# ------------------------------------------------------------------ kesim

def _ass_time(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _wrap(text: str, width: int) -> str:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return r"\N".join(lines)


def ass_for(clip: Clip, cues: list[tuple[float, float, str]]) -> str:
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            "Style: Cap,Inter,62,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,0,2,70,70,470,1\n"
            f"Style: Top,Inter,70,{ACCENT_BGR},&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,0,8,70,70,"
            "300,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ev = []
    d = clip.duration
    ev.append(f"Dialogue: 0,{_ass_time(0)},{_ass_time(max(0.1, d - 3))},Top,,0,0,0,,{_wrap(clip.hook, 24)}")
    ev.append(f"Dialogue: 0,{_ass_time(max(0.1, d - 3))},{_ass_time(d)},Top,,0,0,0,,FULL STORY\\NLINK BELOW")
    for a, b, t in cues:
        if b <= clip.start or a >= clip.end:
            continue
        ev.append(f"Dialogue: 0,{_ass_time(a - clip.start)},{_ass_time(min(b, clip.end) - clip.start)},Cap,,0,0,0,,"
                  f"{_wrap(' '.join(t.split()), 28)}")
    return head + "\n".join(ev) + "\n"


def srt_for(clip: Clip, cues) -> str:
    from .subtitles import _ts
    rows, n = [], 0
    for a, b, t in cues:
        if b <= clip.start or a >= clip.end:
            continue
        n += 1
        rows.append(f"{n}\n{_ts(max(0, a - clip.start))} --> {_ts(min(b, clip.end) - clip.start)}\n{t}\n")
    return "\n".join(rows)


def cut(video: Path, clip: Clip, cues, out_mp4: Path, cover: Path) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="kes-"))
    try:
        ass = tmp / "c.ass"
        ass.write_text(ass_for(clip, cues), encoding="utf-8")
        d = clip.duration
        fc = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
              "boxblur=24:2,eq=brightness=-0.18[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2,"
              f"ass={ass.name}[v];[0:a]afade=t=in:d=0.15,afade=t=out:st={max(0, d - 0.4):.2f}:d=0.4[aud]")
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", f"{clip.start:.3f}", "-t", f"{d:.3f}",
                        "-i", str(Path(video).resolve()), "-filter_complex", fc, "-map", "[v]", "-map", "[aud]",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(Path(out_mp4).resolve())],
                       check=True, cwd=tmp)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", "1.0", "-i", str(out_mp4), "-frames:v", "1",
                        str(cover)], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def slug(text: str, n: int = 3) -> str:
    w = [x for x in re.findall(r"[a-z0-9]+", text.lower()) if x not in {"the", "a", "of", "in", "is", "and", "to"}]
    return "-".join(w[:n]) or "kesit"


def title_for(clip: Clip) -> str:
    t = clip.hook.rstrip(".")
    if len(t) > 70:
        t = t[:67].rsplit(" ", 1)[0] + "…"
    return f"{t} #shorts"


def upload_text(clip: Clip, long_title: str, long_meta: dict) -> str:
    desc = long_meta.get("description", "")
    i = desc.find("Sources")
    tail = desc[i:] if i >= 0 else ""
    body = f"{clip.hook}\n\nFrom our full video \"{long_title}\". Full story: link below.\n\n{tail}".strip()
    tags = ", ".join(long_meta.get("tags", []))
    return f"BAŞLIK\n{title_for(clip)}\n\nAÇIKLAMA\n{body}\n\nETİKETLER\n{tags}\n"


def build(project, folder: Path, n: int = 6, long_key: str = "uzun-video", do_cut: bool = True) -> dict:
    from .yayin.paket import parse_upload_text
    folder = Path(folder)
    video = folder / f"{long_key}.mp4"
    srt_p = next((p for p in (folder / f"{long_key}-altyazi.en.srt", folder / f"{long_key}.srt") if p.is_file()), None)
    if project.long is None or not srt_p or (do_cut and not video.is_file()):
        raise FileNotFoundError(f"{folder}: {long_key}.mp4 ve İngilizce SRT gerekli")
    srt = srt_p.read_text(encoding="utf-8")
    cues = _srt_cues(srt)
    segs = [{"id": s.id, "role": s.role, "say": s.say, "chapter": s.chapter} for s in project.long.segments]
    spans = timeline_from_segments(segs, cues[-1][1], srt)
    existing = [" ".join(s.say for s in sh.segments) for sh in project.shorts]
    chosen = pick(candidates(spans), existing, n)
    meta_p = folder / f"{long_key}-yukleme-metni.txt"
    meta = parse_upload_text(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
    written = []
    for k, c in enumerate(chosen, 1):
        key = f"short-k{k}-{slug(c.hook)}"
        if do_cut:
            cut(video, c, cues, folder / f"{key}.mp4", folder / f"{key}-kapak.png")
        (folder / f"{key}-altyazi.en.srt").write_text(srt_for(c, cues), encoding="utf-8")
        (folder / f"{key}-yukleme-metni.txt").write_text(upload_text(c, project.long.title, meta), encoding="utf-8")
        written.append({"anahtar": key, "bas": round(c.start, 2), "son": round(c.end, 2), "sure": round(c.duration, 1),
                        "bolum": c.chapter, "kanca": c.hook, "baslik": title_for(c)})
    return {"kesitler": written, "aday": len(candidates(spans))}


def weekly_plan(folder: Path, start_text: str | None) -> str:
    """Paket klasörünün tamamı için V3 takvimi (uzun video önce, Short'lar günde bir) ve onay komutu."""
    from .yayin import paket
    items = paket.discover(Path(folder), use_probe=False)
    lines = ["# Haftalık yayın planı", "",
             "Hiçbir şey zamanlanmadı. Onaydan sonra tek komut (önce deneme, sonra --gercek):", ""]
    if not start_text:
        lines += ["İlk yayın zamanı verilmedi (`--zaman`); tarihler için yeniden çalıştır.", ""]
        entries = paket.schedule(items, None, "v3")
    else:
        entries = paket.schedule(items, paket.parse_time(start_text), "v3")
        lines += ["```", f"python -m hat yayinla {folder} --zaman {start_text} --takvim v3", "```", ""]
    lines += ["| Öğe | Tür | Başlık | Yayın (TR) |", "|---|---|---|---|"]
    for e in entries:
        local = e.publish_at.astimezone(paket.ISTANBUL) if e.publish_at else None
        when = f"{GUNLER[local.weekday()]} {local:%d.%m %H:%M}" if local else "-"
        lines.append(f"| {e.item.key} | {'uzun' if e.item.kind == 'long' else 'Short'} | "
                     f"{e.item.title.replace('|', '/')} | {when} |")
    return "\n".join(lines) + "\n"


def calistir(proje: str, dizin: str, adet: int = 6, zaman: str | None = None) -> int:
    from .script import load_project
    project = load_project(proje)
    res = build(project, Path(dizin), adet)
    plan = weekly_plan(Path(dizin), zaman)
    (Path(dizin) / "haftalik-plan.md").write_text(plan, encoding="utf-8")
    print(f"{res['aday']} aday, {len(res['kesitler'])} kesit:")
    for k in res["kesitler"]:
        print(f"- {k['anahtar']}: {k['sure']} sn ({k['bolum']}) \"{k['kanca']}\"")
    print()
    print(plan)
    return 0 if len(res["kesitler"]) >= 5 else 2

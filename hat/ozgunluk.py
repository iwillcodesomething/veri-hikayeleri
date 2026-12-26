"""Format V3: originality checks for the YouTube Partner Program.

YouTube reviews a channel as a whole and does not pay for "inauthentic" content: videos that look made with a
template, feel interchangeable after a few uploads, or are built to shock (see docs/FORMAT-V3.md §1). This module

* fingerprints every finished video (title and its pattern, thumbnail hash and pattern, hook type, look,
  shot sequence, opening words, narration 6-grams) into a registry, and
* compares a new project with that registry and with its own pieces before it is offered for upload.

The registry lives in the shared project folder so every weekly run sees every earlier video:
``HAT_OZGUNLUK=/mnt/project-files/youtube/ozgunluk-kaydi.json`` (default: ``data/ozgunluk-kaydi.json``).
"""
from __future__ import annotations

import difflib
import json
import os
import re
import zlib
from datetime import datetime, timezone
from pathlib import Path

from . import config

FAMILIES = {"money", "health", "work", "tech", "energy", "population", "other"}
SENSITIVE_FAMILIES = {"money", "health"}          # YouTube: no AI "expert" persona on finance / health / legal
HOOK_TYPES = {"number", "versus", "question", "map", "countdown", "timeline", "you"}
THUMB_PATTERNS = {"big_number", "versus", "map", "before_after", "chart", "question", "rank"}

# Words that sell shock; at most one per title, and only with data behind it (title_basis, FORMAT-V2 §7).
SENSATIONAL = {"shocking", "insane", "terrifying", "scary", "disappearing", "collapse", "collapsing", "dying",
               "destroyed", "doomed", "crisis", "nightmare", "horrifying", "unbelievable", "secret", "exposed"}
ALLOWED_CAPS = {"US", "USA", "UK", "UN", "EU", "GDP", "AI", "CO2", "WHO", "OECD", "TV", "PC"}
EXPERT_PERSONA = re.compile(r"\b(i\s*(?:'m|’m| am)|as)\s+(?:a|an|your)?\s*(?:doctor|nurse|physician|lawyer|"
                            r"financial (?:adviser|advisor|expert|planner)|economist|expert|pharmacist|dietitian)\b",
                            re.I)
NOT_ADVICE = "This video describes public data. It is not financial, medical or legal advice."

TEXT_MAX = 0.03         # 6-gram Jaccard
STRUCT_MAX = 0.60       # shot-type sequence similarity
TITLE_MAX = 0.70        # word-level title similarity
THUMB_MIN_BITS = 12     # dHash distance (of 64) between thumbnails
COVER_MIN_BITS = 8      # between Short covers of the same project
END_CARD_MIN = 8.0      # seconds: room for an end screen on the long video
CHAPTER_MAX = 150.0     # seconds: a re-hook at least every 2.5 minutes
LONG_MIN_V3, LONG_MAX_V3 = 9 * 60.0, 16 * 60.0


def registry_path() -> Path:
    return Path(os.environ.get("HAT_OZGUNLUK", config.DATA_DIR / "ozgunluk-kaydi.json"))


def load_registry(path: Path | None = None) -> list[dict]:
    path = path or registry_path()
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("videos", [])


def save_registry(entries: list[dict], path: Path | None = None) -> Path:
    path = path or registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = sorted(entries, key=lambda e: (e.get("added", ""), e["project"], e["piece"]))
    path.write_text(json.dumps({"about": "Format V3 originality fingerprints (hat/ozgunluk.py)", "videos": entries},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


# --- fingerprints -------------------------------------------------------------------------------------------------

def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def ngram_hashes(text: str, n: int = 6) -> list[int]:
    w = words(text)
    return sorted({zlib.crc32(" ".join(w[i:i + n]).encode()) for i in range(len(w) - n + 1)})


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    return len(a & b) / max(1, len(a | b))


def title_pattern(title: str) -> str:
    """Coarse shape of a title, so the channel does not repeat one formula ("X Is Y: N vs M") every week."""
    t = title.strip()
    low = t.lower()
    if t.endswith("?"):
        return "question"
    if re.search(r"\b(vs\.?|versus)\b", low) or re.search(r"\d.*\bor\b.*\d", low):
        return "versus"
    if re.search(r"\b(you|your|you'd|you're)\b", low):
        return "you"
    if re.match(r"^(why|how|what|who|which|is|are|can|do|does|did|will|would)\b", low):
        return "question"
    if re.match(r"^[\$€£]?\d", t):
        return "number_first"
    if ":" in t or " — " in t or " - " in t:
        return "two_part"
    return "statement"


def title_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, words(a), words(b)).ratio()


def dhash(path: Path | str, size: int = 8) -> int:
    from PIL import Image
    im = Image.open(path).convert("L").resize((size + 1, size), Image.LANCZOS)
    import numpy as np
    px = np.asarray(im, dtype=np.int16).ravel().tolist()
    bits = 0
    for y in range(size):
        row = px[y * (size + 1):(y + 1) * (size + 1)]
        for x in range(size):
            bits = (bits << 1) | (row[x] > row[x + 1])
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def fingerprint(project, piece, thumb: Path | str | None = None) -> dict:
    raw = project.raw
    say = " ".join(s.say for s in piece.segments if s.role != "intro")
    return {
        "project": project.id,
        "piece": piece.id,
        "kind": piece.kind,
        "title": piece.title,
        "title_pattern": title_pattern(piece.title),
        "family": raw.get("family", "other"),
        "hook_type": raw.get("hook_type") if piece.kind == "long" else None,
        "thumbnail_pattern": raw.get("thumbnail_pattern") if piece.kind == "long" else None,
        "look": raw.get("look", "gece"),
        "shots": [s.visual.get("type") for s in piece.segments],
        "opening": " ".join(words(piece.segments[0].say)[:8]),
        "ngrams": ngram_hashes(say),
        "dhash": f"{dhash(thumb):016x}" if thumb and Path(thumb).exists() else None,
        "added": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def register(project, thumbs: dict[str, Path | str | None], path: Path | None = None) -> Path:
    """Replace this project's entries in the registry with fresh fingerprints (idempotent)."""
    entries = [e for e in load_registry(path) if e["project"] != project.id]
    for piece in project.pieces():
        entries.append(fingerprint(project, piece, thumbs.get(piece.id)))
    return save_registry(entries, path)


# --- checks -------------------------------------------------------------------------------------------------------

def _runs(seq) -> int:
    run = worst = 1
    for a, b in zip(seq, seq[1:]):
        run = run + 1 if a == b else 1
        worst = max(worst, run)
    return worst


def _shots(fp: dict) -> list[str]:
    """Shot sequence without a Short's closing card: YouTube allows the same outro on every video, and in a 6–7 shot
    Short that one card alone would add up to 0.17 to every comparison (FORMAT-V3 §3.2)."""
    s = list(fp["shots"])
    return s[:-1] if fp["kind"] == "short" and len(s) > 1 and s[-1] == "endcard" else s


def content_checks(g, project) -> None:
    """V3 script rules that need no render: angle, commentary, open loop, honesty, persona, title."""
    raw, long = project.raw, project.long
    grp = "5. Format V3 — senaryo"
    fam = raw.get("family")
    g.add(grp, "Konu ailesi seçili (money / health / work / tech / energy / population / other)", fam in FAMILIES,
          str(fam))
    ang = raw.get("angle") or {}
    g.add(grp, "Özgün açı yazılı: angle.thesis ve angle.counterpoint", bool(ang.get("thesis")) and
          bool(ang.get("counterpoint")), (ang.get("thesis") or "")[:90])
    g.add(grp, "Kanca türü ve küçük resim kalıbı seçili", raw.get("hook_type") in HOOK_TYPES and
          raw.get("thumbnail_pattern") in THUMB_PATTERNS, f"{raw.get('hook_type')} / {raw.get('thumbnail_pattern')}")
    from .v2.style import LOOKS
    g.add(grp, "Görsel tema (look) seçili", raw.get("look") in LOOKS, f"{raw.get('look')} (seçenekler: "
          + ", ".join(LOOKS) + ")")
    if long is not None:
        segs = long.segments
        takes = [i for i, s in enumerate(segs) if s.role == "take"]
        g.add(grp, "Kendi yorumumuz: en az 2 'take' bölümü, biri videonun ikinci yarısında",
              len(takes) >= 2 and any(i >= len(segs) / 2 for i in takes), f"{len(takes)} take")
        g.add(grp, "Çekince (verinin sınırı) söyleniyor", any(s.role == "caveat" for s in segs))
        loop = raw.get("open_loop") or {}
        ids = [s.id for s in segs]
        pi = ids.index(loop["promise"]) if loop.get("promise") in ids else None
        qi = ids.index(loop["payoff"]) if loop.get("payoff") in ids else None
        g.add(grp, "Açık döngü: ilk %20'de verilen söz, son üçte birde cevaplanıyor (open_loop)",
              pi is not None and qi is not None and pi <= 0.2 * len(ids) and qi >= len(ids) * 2 / 3,
              f"söz {loop.get('promise')} → cevap {loop.get('payoff')}")
        ch = [s for s in segs if s.chapter]
        g.add(grp, "Bölüm sayısı ≥ 6 (her 1,5–2,5 dk'da yeniden kanca)", len(ch) >= 6, f"{len(ch)} bölüm")
    from .uzun_tutma import script_gate_checks  # V19: başlık rakamı ve 90. sn kancası, render öncesi (uyarı)
    script_gate_checks(g, project)
    all_say = " ".join(s.say for p in project.pieces() for s in p.segments)
    m = EXPERT_PERSONA.search(all_say)
    g.add(grp, "Anlatıcı uzman/kişi gibi konuşmuyor (YouTube: hassas konuda yapay zekâ personası yok)", not m,
          m.group(0) if m else "")
    for piece in project.pieces():
        t = piece.title
        hits = [w for w in words(t) if w in SENSATIONAL]
        caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", t) if w not in ALLOWED_CAPS]
        g.add(grp, f"{piece.id}: başlıkta en fazla 1 abartı kelimesi, büyük harfle bağırma yok",
              len(hits) <= 1 and not caps, ", ".join(hits + caps))
    if project.shorts:
        pats = [title_pattern(p.title) for p in project.shorts]
        g.add(grp, "Short başlıkları tek kalıpta değil", len(project.shorts) < 3 or len(set(pats)) >= 2,
              ", ".join(pats))
        bad = [p.id for p in project.shorts if p.segments[-1].visual.get("type") == "endcard"
               and not re.search(r"full|story|video|watch", str(p.segments[-1].visual.get("text", "")) + " "
                                 + str(p.segments[-1].visual.get("button", "")), re.I)]
        g.add(grp, "Short'lar uzun videoya yönlendiriyor (kapanış kartı 'full story / watch')",
              project.long is None or not bad, ", ".join(bad))
    if fam in SENSITIVE_FAMILIES:
        g.add(grp, "Para/sağlık konusu: açıklamada 'tavsiye değildir' satırı", True, NOT_ADVICE)
        g.add(grp, "Para/sağlık konusu: Ekrem'in sesiyle giriş (önerilir, zorunlu değil)",
              any(s.role == "intro" for p in project.pieces() for s in p.segments),
              "yok: projects/<id>/ses/giris.* eklenirse otomatik girer", warn_only=True)


def registry_checks(g, project, thumbs: dict[str, Path | str | None] | None = None,
                    registry: list[dict] | None = None) -> None:
    """Compare every piece with earlier videos (other projects) in the registry."""
    reg = [e for e in (load_registry() if registry is None else registry) if e["project"] != project.id]
    grp = "6. Özgünlük — önceki videolarla"
    if not reg:
        g.add(grp, "Önceki video kaydı", True, "kayıt boş; ilk video", warn_only=True)
    thumbs = thumbs or {}
    for piece in project.pieces():
        fp = fingerprint(project, piece, thumbs.get(piece.id))
        same = [e for e in reg if e["kind"] == piece.kind]
        tx = max(((jaccard(fp["ngrams"], e["ngrams"]), e) for e in same), default=(0.0, None), key=lambda x: x[0])
        g.add(grp, f"{piece.id}: metin örtüşmesi < {TEXT_MAX}", tx[0] < TEXT_MAX,
              f"en yüksek {tx[0]:.3f}" + (f" ({tx[1]['project']}/{tx[1]['piece']})" if tx[1] else ""))
        st = max(((difflib.SequenceMatcher(None, _shots(fp), _shots(e)).ratio(), e) for e in same),
                 default=(0.0, None), key=lambda x: x[0])
        g.add(grp, f"{piece.id}: çekim dizisi benzerliği < {STRUCT_MAX}", st[0] < STRUCT_MAX,
              f"en yüksek {st[0]:.2f}" + (f" ({st[1]['project']}/{st[1]['piece']})" if st[1] else ""))
        op = [e for e in reg if e["opening"] == fp["opening"]]
        g.add(grp, f"{piece.id}: açılış cümlesi yeni", not op, ", ".join(f"{e['project']}/{e['piece']}" for e in op))
        ti = max(((title_similarity(fp["title"], e["title"]), e) for e in reg), default=(0.0, None),
                 key=lambda x: x[0])
        g.add(grp, f"{piece.id}: başlık önceki başlıklara benzemiyor (< {TITLE_MAX})", ti[0] < TITLE_MAX,
              f"en yakın {ti[0]:.2f}" + (f" “{ti[1]['title']}”" if ti[1] else ""))
        if fp["dhash"]:
            hs = [(hamming(int(fp["dhash"], 16), int(e["dhash"], 16)), e) for e in reg if e.get("dhash")]
            d, e = min(hs, default=(64, None), key=lambda x: x[0])
            g.add(grp, f"{piece.id}: küçük resim/kapak öncekilerden farklı (dHash ≥ {THUMB_MIN_BITS}/64)",
                  d >= THUMB_MIN_BITS, f"en yakın {d} bit" + (f" ({e['project']}/{e['piece']})" if e else ""))
    if project.long is not None:
        prev = [e for e in reg if e["kind"] == "long"]
        last2 = prev[-2:]
        raw = project.raw
        pat = title_pattern(project.long.title)
        g.add(grp, "Uzun video başlık kalıbı son 2 uzun videodan farklı", all(e["title_pattern"] != pat for e in last2),
              f"{pat}; önceki: {[e['title_pattern'] for e in last2]}")
        g.add(grp, "Küçük resim kalıbı son 2 uzun videodan farklı",
              all(e.get("thumbnail_pattern") != raw.get("thumbnail_pattern") for e in last2),
              f"{raw.get('thumbnail_pattern')}; önceki: {[e.get('thumbnail_pattern') for e in last2]}")
        if prev:
            g.add(grp, "Kanca türü ve görsel tema bir önceki uzun videodan farklı",
                  prev[-1].get("hook_type") != raw.get("hook_type") and prev[-1].get("look") != raw.get("look", "gece"),
                  f"önceki: {prev[-1].get('hook_type')} / {prev[-1].get('look')}; bu: {raw.get('hook_type')} / "
                  f"{raw.get('look', 'gece')}")


def internal_checks(g, project, thumbs: dict[str, Path | str | None]) -> None:
    """Short covers of one project must not be the same picture with new words."""
    grp = "6. Özgünlük — proje içi"
    covers = [(p.id, dhash(thumbs[p.id])) for p in project.shorts if thumbs.get(p.id) and Path(thumbs[p.id]).exists()]
    close = [(a, b, hamming(x, y)) for i, (a, x) in enumerate(covers) for b, y in covers[i + 1:]
             if hamming(x, y) < COVER_MIN_BITS]
    g.add(grp, f"Short kapakları birbirinden farklı (dHash ≥ {COVER_MIN_BITS}/64)", not close,
          ", ".join(f"{a}~{b} {d} bit" for a, b, d in close))


def long_timing_checks(g, project, lg: dict) -> None:
    grp = "5. Format V3 — izlenme süresi"
    d = lg["duration"]
    g.add(grp, "Uzun video 9–16 dk (hedef 10–14 dk)", LONG_MIN_V3 <= d <= LONG_MAX_V3, f"{d / 60:.1f} dk")
    chs = lg["chapters"]
    ends = [b for b, _ in chs[1:]] + [d]
    long_ch = [f"{n} {(e - a) / 60:.1f} dk" for (a, n), e in zip(chs, ends) if e - a > CHAPTER_MAX]
    g.add(grp, f"Hiçbir bölüm {CHAPTER_MAX / 60:.1f} dk'yı geçmiyor", not long_ch, ", ".join(long_ch))
    last = (lg.get("shots") or [0.0])[-1]
    g.add(grp, f"Son kart ≥ {END_CARD_MIN:.0f} sn (Studio'da bitiş ekranı için)", last >= END_CARD_MIN,
          f"{last:.1f} sn; kısaysa kapanış bölümüne hold ekle")
    if lg.get("srt") and project.long is not None:  # V15: ana rakam ilk 30 sn'de, 90. sn civarı yeniden kanca (uyarı)
        from .uzun_tutma import gate_checks
        gate_checks(g, project.long.title, lg["srt"])


def describe_v3(project) -> str:
    """Extra description lines for Format V3 (added by hat/v2/build.description)."""
    out = []
    ang = project.raw.get("angle") or {}
    if ang.get("thesis"):
        out.append("Our take: " + ang["thesis"].strip())
    if project.raw.get("family") in SENSITIVE_FAMILIES:
        out.append(NOT_ADVICE)
    return "\n\n".join(out)


def apply_voice_intro(project, piece) -> bool:
    """Insert Ekrem's recorded intro after the hook if the file exists; otherwise leave the piece unchanged."""
    from .script import Segment
    vi = project.raw.get("voice_intro") or {}
    if piece.kind != "long" or not vi.get("say") or any(s.role == "intro" for s in piece.segments):
        return False
    found = None
    for cand in ([vi["file"]] if vi.get("file") else []) + [f"ses/giris.{e}" for e in ("wav", "m4a", "mp3", "ogg",
                                                                                      "flac", "aac", "opus")]:
        p = Path(cand) if Path(cand).is_absolute() else project.path / cand
        if p.exists():
            found = p
            break
    if not found:
        return False
    vis = dict(vi.get("visual") or piece.segments[0].visual)
    vis["audio_file"] = str(found)
    vis.setdefault("hold", 0.25)
    piece.segments.insert(1, Segment("ekrem-giris", "intro", " ".join(vi["say"].split()), vis))
    return True

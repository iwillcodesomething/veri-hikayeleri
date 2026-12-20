"""V6: topluluk gönderisi, anket ve yorum cevabı taslakları. Hiçbir şey gönderilmez.

- `python -m hat topluluk <id>`: senaryodan (API'siz) her uzun video için
  * yayından bir gün önce "yarın" gönderisi,
  * "rakamı tahmin et" anketi (doğru değer + 3 yanlış seçenek, aynı ondalık) ve 2 gün sonra cevap gönderisi,
  * sabit yorum (V4 ile aynı biçim).
  Senaryoda `poll: {question, options, answer}` varsa o kullanılır.
- `python -m hat yorumlar` (yayin/cli): kanalın son yorumlarını salt okunur okur (commentThreads.list), türüne göre
  ayırır (soru / düzeltme / övgü / istenmeyen / diğer) ve kanalın henüz cevap vermediği yorumlara taslak yazır.

Topluluk gönderileri, anketler ve yorum sabitleme için herkese açık API yok: Ekrem Studio'da yapıştırır.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from . import config

NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(?![\w])")


def _decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def _fmt(v: float, dec: int, thousands: bool) -> str:
    s = f"{v:,.{dec}f}" if thousands else f"{v:.{dec}f}"
    return s


def distractors(shown: str, seed: str) -> list[str]:
    """Doğru değerin yanına 3 makul yanlış seçenek (biri büyük, biri küçük, biri yakın). Yıllar için ±yıl."""
    thousands = "," in shown
    v = float(shown.replace(",", ""))
    dec = _decimals(shown.replace(",", ""))
    if dec == 0 and 1800 <= v <= 2200:              # yıl
        offs = [-31, -12, 16]
        cands = [str(int(v + o)) for o in offs]
    else:
        factors = [0.55, 0.8, 1.35]
        cands = [_fmt(v * f, dec, thousands) for f in factors]
        cands = [c if c != shown else _fmt(v * 1.5, dec, thousands) for c in cands]
    h = int(hashlib.sha1(seed.encode()).hexdigest(), 16)
    return cands[h % 3:] + cands[:h % 3]


def auto_poll(project) -> dict | None:
    """Kanca bölümündeki ilk rakamlı cümleden anket."""
    piece = project.long or (project.shorts[0] if project.shorts else None)
    if piece is None:
        return None
    for seg in piece.segments:
        for sent in seg.sentences():
            m = NUM.search(sent)
            if not m:
                continue
            shown = m.group(1)
            q = sent[:m.start()] + "___" + sent[m.end():]
            opts = distractors(shown, project.id) + [shown]
            h = int(hashlib.sha1((project.id + shown).encode()).hexdigest(), 16) % 4
            opts.insert(h, opts.pop())       # doğru cevap sabit bir yerde değil, ama her üretimde aynı
            return {"question": f"Guess the number: {q.strip()}", "options": opts, "answer": shown,
                    "sentence": sent}
    return None


def drafts(project) -> dict:
    raw = project.raw
    long = project.long
    title = long.title if long else project.shorts[0].title
    poll = raw.get("poll") or auto_poll(project)
    thesis = (raw.get("angle") or {}).get("thesis", "")
    out = {
        "yarin": (f"Tomorrow on Curvelore: \"{title}\".\n\n"
                  + (f"One number to think about before then: {poll['sentence'].replace(poll['answer'], '?')}"
                     if poll else "A new data story, every number from open data.")),
        "anket": poll,
        "cevap": (f"Answer: {poll['answer']}. {poll['sentence']}\n\nThe full story, with the data behind it, is in "
                  f"\"{title}\" (link in the video description and on our channel page).") if poll else None,
    }
    if thesis:
        from .yayin.duzen import comment_question, pinned_comment
        out["sabit_yorum"] = pinned_comment(thesis, comment_question(raw.get("family")))
    return out


def render_markdown(project, d: dict) -> str:
    lines = [f"# Topluluk taslakları: {project.id}", "",
             "Hiçbiri gönderilmedi. Studio → Oluştur → Gönderi oluştur (topluluk sekmesi açıksa); sabit yorum: video → "
             "Yorumlar → yaz → ⋮ → Sabitle.", "",
             "## 1. Yayından bir gün önce (metin gönderisi)", "", "```", d["yarin"], "```", ""]
    if d.get("anket"):
        p = d["anket"]
        lines += ["## 2. Yayın günü: anket", "", "```", p["question"], "```", "",
                  "Seçenekler (sırayla):", ""] + [f"- {o}" for o in p["options"]]
        lines += ["", f"Doğru cevap: **{p['answer']}** (cümle: \"{p['sentence']}\")", "",
                  "## 3. İki gün sonra: cevap", "", "```", d["cevap"], "```", ""]
    if d.get("sabit_yorum"):
        lines += ["## 4. Sabit yorum", "", "```", d["sabit_yorum"], "```", ""]
    return "\n".join(lines)


def calistir(proje: str) -> int:
    from .script import load_project
    project = load_project(proje)
    d = drafts(project)
    out = config.BUILD_DIR / project.id / "topluluk.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    md = render_markdown(project, d)
    out.write_text(md, encoding="utf-8")
    print(md)
    print("Yazıldı:", out)
    return 0


# ------------------------------------------------------------------ yorumlar (salt okunur)

SPAM = re.compile(r"(https?://|www\.|t\.me/|whats ?app|telegram|sub ?4 ?sub|check (out )?my channel|promo|crypto|"
                  r"bitcoin|forex|investment advisor|earn \$|dm me|onlyfans)", re.I)
CORRECTION = re.compile(r"\b(wrong|incorrect|not true|actually|mistake|error|false|misleading|source\??|outdated|"
                        r"you forgot|that's not)\b", re.I)
PRAISE = re.compile(r"\b(great|love|amazing|awesome|thanks?|thank you|well done|excellent|beautiful|fascinating|"
                    r"good video|nice)\b", re.I)
QUESTION = re.compile(r"(\?\s*$|^\s*(why|how|what|which|who|when|where|is|are|can|could|do|does|will|would)\b)", re.I)


def classify(text: str) -> str:
    if SPAM.search(text):
        return "istenmeyen"
    if CORRECTION.search(text):
        return "duzeltme"
    if QUESTION.search(text.strip()):
        return "soru"
    if PRAISE.search(text):
        return "ovgu"
    return "diger"


REPLIES = {
    "duzeltme": "Thanks for flagging this. Every number in the video is recomputed from the open dataset linked in the "
                "description; we'll check this point against it and pin a correction if we got it wrong.",
    "soru": "Good question. [Kısa cevap: verideki rakamla, kaynak belirterek; tavsiye değil.] The dataset is linked in "
            "the description if you want to dig in.",
    "ovgu": "Thank you! What should we chart next?",
    "diger": "Thanks for watching and for the comment.",
}


def read_comments(client, max_results: int = 100) -> list[dict]:
    from .yayin.google import API
    ch = client.get(f"{API}/channels", {"part": "id", "mine": "true"}, where="channels.list")["items"][0]["id"]
    d = client.get(f"{API}/commentThreads", {"part": "snippet,replies", "allThreadsRelatedToChannelId": ch,
                                             "maxResults": max_results, "order": "time", "textFormat": "plainText"},
                   where="commentThreads.list")
    out = []
    for t in d.get("items", []):
        top = t["snippet"]["topLevelComment"]["snippet"]
        replies = (t.get("replies") or {}).get("comments", [])
        answered = any(r["snippet"].get("authorChannelId", {}).get("value") == ch for r in replies)
        if top.get("authorChannelId", {}).get("value") == ch:
            continue                                    # kanalın kendi yorumu
        text = top.get("textOriginal") or top.get("textDisplay", "")
        kind = classify(text)
        out.append({"id": t["id"], "video": t["snippet"].get("videoId"), "yazar": top.get("authorDisplayName", ""),
                    "tarih": top.get("publishedAt", "")[:10], "metin": text, "begeni": top.get("likeCount", 0),
                    "tur": kind, "cevaplandi": answered,
                    "taslak": None if answered or kind == "istenmeyen" else REPLIES[kind]})
    return out


def render_comments(rows: list[dict]) -> str:
    names = {"duzeltme": "Düzeltme", "soru": "Soru", "ovgu": "Övgü", "diger": "Diğer", "istenmeyen": "İstenmeyen"}
    lines = ["# Yorumlar (salt okunur) ve cevap taslakları", "",
             "Hiçbir cevap gönderilmedi. Önce düzeltmeler ve sorular; istenmeyenleri Studio'da gizle.", ""]
    if not rows:
        lines.append("Yeni yorum yok.")
    for kind in ("duzeltme", "soru", "ovgu", "diger", "istenmeyen"):
        group = [r for r in rows if r["tur"] == kind]
        if not group:
            continue
        lines += [f"## {names[kind]} ({len(group)})", ""]
        for r in group:
            text = " ".join(r["metin"].split())[:300].replace("`", "'")
            lines.append(f"- {r['tarih']} · {r['yazar']} · video {r['video']}: \"{text}\""
                         + (" (kanal cevap vermiş)" if r["cevaplandi"] else ""))
            if r["taslak"]:
                lines += ["", "  ```", f"  {r['taslak']}", "  ```"]
        lines.append("")
    return "\n".join(lines)


def write_comments(rows: list[dict], out: Path) -> Path:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "yorumlar.md"
    p.write_text(render_comments(rows), encoding="utf-8")
    return p

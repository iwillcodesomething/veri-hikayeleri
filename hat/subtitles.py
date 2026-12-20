"""SRT subtitles and burned-in caption chunks from sentence timings."""
from __future__ import annotations

import re

from .tts import Line


# A caption chunk should not end on a word that leans on the next one.
_LEANING = {"a", "an", "the", "of", "in", "on", "to", "and", "or", "for", "from", "with", "at", "by", "its",
            "their", "than", "as", "that", "is", "was", "are", "were", "into", "about", "more", "just"}


def _split_words(text: str, max_chars: int) -> list[str]:
    words, out, cur = text.split(), [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > max_chars:
            carry = []
            while len(cur) > 1 and cur[-1].lower().strip(",.") in _LEANING:
                carry.insert(0, cur.pop())
            out.append(" ".join(cur))
            cur = carry + [w]
        else:
            cur.append(w)
    if cur:
        out.append(" ".join(cur))
    return out


def _clauses(text: str, max_chars: int) -> list[str]:
    """Split on clause punctuation first, then by length."""
    if len(text) <= max_chars:
        return [text]
    parts = re.split(r"(?<=[,;:—])\s+", text)
    out: list[str] = []
    for p in parts:
        if out and len(out[-1]) + 1 + len(p) <= max_chars:
            out[-1] = f"{out[-1]} {p}"
        elif len(p) <= max_chars:
            out.append(p)
        else:
            out += _split_words(p, max_chars)
    return out


def chunks_for(lines: list[Line], max_chars: int) -> list[tuple[float, float, str]]:
    """Distribute each sentence's time over its chunks by character count."""
    out = []
    for ln in lines:
        parts = _clauses(ln.text, max_chars)
        total = sum(len(p) for p in parts) or 1
        t = ln.start
        for p in parts:
            d = (ln.end - ln.start) * len(p) / total
            out.append((t, t + d, p))
            t += d
    return out


def _ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _two_lines(text: str, width: int = 42) -> str:
    if len(text) <= width:
        return text
    words = text.split()
    best, best_diff = text, 10**9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) <= width and len(b) <= width and abs(len(a) - len(b)) < best_diff:
            best, best_diff = f"{a}\n{b}", abs(len(a) - len(b))
    return best


def srt(lines: list[Line], max_chars: int = 84) -> str:
    entries = []
    for i, (a, b, txt) in enumerate(chunks_for(lines, max_chars), start=1):
        entries.append(f"{i}\n{_ts(a)} --> {_ts(b)}\n{_two_lines(txt)}\n")
    return "\n".join(entries)


def parse_srt(text: str) -> list[tuple[float, float, str]]:
    out = []
    for block in text.strip().split("\n\n"):
        rows = block.splitlines()
        a, b = rows[1].split(" --> ")

        def sec(x):
            h, m, rest = x.split(":")
            s, ms = rest.split(",")
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

        out.append((sec(a), sec(b), " ".join(rows[2:])))
    return out

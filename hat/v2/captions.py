"""Kinetic word captions: 1-3 words at a time, the spoken word lit up.

Kokoro gives sentence-level audio, so word times are estimated inside each
sentence from the length of the spoken form of every word. The error is a
few hundred milliseconds at worst, small next to a 2-3 word caption chunk.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .draw import back_out, clamp, place, text_img
from .style import C, col

ONES = "zero one two three four five six seven eight nine".split()


@dataclass
class Word:
    text: str
    start: float
    end: float
    emph: bool = False


def _spoken_len(w: str) -> float:
    core = w.strip(".,!?;:\"'()")
    digits = sum(ch.isdigit() for ch in core)
    n = len(core) - digits + digits * 4.5  # "0.72" → "zero point seven two"
    if "." in core and digits:
        n += 5
    if re.search(r"[,;:—]$", w) or w.endswith("."):
        n += 3  # the pause after punctuation
    return max(n, 1.5)


def words_for(lines, emph_words: set[str] | None = None) -> list[Word]:
    """lines: tts.Line objects (text, start, end)."""
    out = []
    emph_words = {e.lower() for e in (emph_words or set())}
    for ln in lines:
        ws = ln.text.split()
        weights = [_spoken_len(w) for w in ws]
        total = sum(weights)
        t = ln.start
        for w, k in zip(ws, weights):
            d = (ln.end - ln.start) * k / total
            bare = w.strip(".,!?;:\"'()").lower()
            out.append(Word(w, t, t + d, any(ch.isdigit() for ch in w) or bare in emph_words))
            t += d
    return out


_LEAN = {"a", "an", "the", "of", "in", "on", "to", "and", "or", "for", "from", "with", "at", "by", "its", "their",
         "than", "as", "that", "is", "was", "are", "just", "would", "per", "will"}


def chunk(words: list[Word], max_words: int = 3, max_chars: int = 18) -> list[list[Word]]:
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or len(" ".join(x.text for x in cur + [w])) > max_chars):
            carry = []
            while len(cur) > 1 and cur[-1].text.lower().strip(",.") in _LEAN:
                carry.insert(0, cur.pop())
            out.append(cur)
            cur = carry
        cur.append(w)
        if re.search(r"[.!?,;:]$", w.text):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


class Captions:
    def __init__(self, words: list[Word], u: float, width: int, size: float = 92):
        self.groups = chunk(words)
        self.u = u
        self.W = width
        self.size = size * u
        # each group is shown from its first word until the next group starts
        self.spans = []
        for i, g in enumerate(self.groups):
            end = self.groups[i + 1][0].start if i + 1 < len(self.groups) else g[-1].end + 0.25
            self.spans.append((g[0].start, min(end, g[-1].end + 0.6)))

    def draw(self, canvas, t: float, cy: float):
        for g, (a, b) in zip(self.groups, self.spans):
            if not (a <= t < b):
                continue
            pop = 0.82 + 0.18 * back_out((t - a) / 0.09)
            ims = []
            for w in g:
                active = w.start <= t < w.end + 0.05
                c = col("yellow") if w.emph else C["text"]
                if active and not w.emph:
                    c = (255, 255, 255)
                im = text_img(w.text.upper(), "black", int(self.size * (1.08 if active else 1.0)), c,
                              int(9 * self.u), (0, 0, 0))
                ims.append(im)
            gap = 18 * self.u
            total = sum(im.width for im in ims) + gap * (len(ims) - 1)
            scale = pop * min(1.0, self.W * 0.9 / total)
            x = self.W / 2 - total * scale / 2
            for im in ims:
                place(canvas, im, x, cy, scale, clamp((t - a) / 0.05), "lm")
                x += (im.width + gap) * scale
            return

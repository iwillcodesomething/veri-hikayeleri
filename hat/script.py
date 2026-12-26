"""Load and validate a project's script (projects/<id>/script.yaml)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config

# take: our own reading of the data (Format V3); intro: optional human voice slot (Format V3)
ROLES = ["hook", "question", "context", "build", "turn", "payoff", "caveat", "take", "intro", "close"]
VISUAL_TYPES = {"title", "big_number", "line", "bars", "compare", "stacked", "dots", "text", "multiples", "endcard"}
# Format V2 (hat/v2/beats.py)
VISUAL_TYPES_V2 = {"people", "counter", "globe", "rank", "line", "slam", "endcard", "map", "shares", "milestones", "scatter",
                   "quiz"}  # quiz: tahmin Short deneyi (26 Aralık)
NUMBER_RE = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'])")


class ScriptError(ValueError):
    pass


@dataclass
class Segment:
    id: str
    role: str
    say: str
    visual: dict
    chapter: str | None = None

    def sentences(self) -> list[str]:
        return [s.strip() for s in SENTENCE_RE.split(self.say.strip()) if s.strip()]


@dataclass
class Piece:
    """One video: the long video or one Short."""
    id: str
    kind: str  # long | short
    segments: list[Segment]
    title: str = ""
    description: str = ""
    hook_text: str = ""


@dataclass
class Project:
    id: str
    path: Path
    raw: dict
    claims: dict
    long: Piece | None
    shorts: list[Piece] = field(default_factory=list)

    @property
    def datasets(self) -> list[str]:
        return self.raw["datasets"]

    @property
    def voice(self) -> str:
        return self.raw.get("voice", "af_heart")

    @property
    def speed(self) -> float:
        return float(self.raw.get("speed", 1.0))

    def pieces(self) -> list[Piece]:
        return [p for p in (self.long, *self.shorts) if p is not None]

    @property
    def v2(self) -> bool:
        """V2 render engine (Format V3 uses the same engine with stricter rules)."""
        return str(self.raw.get("format", "v1")) in ("v2", "v3")

    @property
    def v3(self) -> bool:
        return str(self.raw.get("format", "v1")) == "v3"


def _segments(items: list[dict], where: str, v2: bool = False) -> list[Segment]:
    segs = []
    seen = set()
    for i, s in enumerate(items):
        sid = s.get("id") or f"{where}-{i:02d}"
        if sid in seen:
            raise ScriptError(f"{where}: yinelenen bölüm kimliği {sid}")
        seen.add(sid)
        role = s.get("role", "build")
        if role not in ROLES:
            raise ScriptError(f"{where}/{sid}: bilinmeyen rol {role}")
        vis = s.get("visual") or {"type": "text", "lines": []}
        if vis.get("type") not in (VISUAL_TYPES_V2 if v2 else VISUAL_TYPES):
            raise ScriptError(f"{where}/{sid}: bilinmeyen görsel türü {vis.get('type')}")
        say = " ".join((s.get("say") or "").split())
        if not say:
            raise ScriptError(f"{where}/{sid}: anlatım boş")
        segs.append(Segment(sid, role, say, vis, s.get("chapter")))
    return segs


def load_project(name: str | Path) -> Project:
    path = Path(name)
    if not path.exists():
        path = config.PROJECTS_DIR / str(name)
    script = path / "script.yaml" if path.is_dir() else path
    with open(script, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    v2 = str(raw.get("format", "v1")) in ("v2", "v3")
    required = ("id", "datasets", "claims") if v2 else ("id", "datasets", "claims", "long")
    for key in required:
        if key not in raw:
            raise ScriptError(f"{script}: '{key}' alanı eksik")
    if v2 and not raw.get("long") and not raw.get("shorts"):
        raise ScriptError(f"{script}: V2/V3 projede en az bir Short ya da uzun video olmalı")
    long = None
    if raw.get("long"):
        long = Piece(raw["id"], "long", _segments(raw["long"]["segments"], "long", v2),
                     title=raw["long"].get("title", ""), description=raw["long"].get("description", ""))
    shorts = []
    for i, sh in enumerate(raw.get("shorts", []), start=1):
        sid = sh.get("id", f"short-{i}")
        shorts.append(Piece(sid, "short", _segments(sh["segments"], sid, v2), title=sh.get("title", ""),
                            description=sh.get("description", ""), hook_text=sh.get("hook_text", "")))
    return Project(raw["id"], script.parent, raw, raw["claims"], long, shorts)


def visual_strings(vis: dict) -> list[str]:
    """All human-readable strings on screen for a visual (for number checks)."""
    out: list[str] = []

    def walk(obj, key=""):
        if isinstance(obj, str):
            if key in {"title", "subtitle", "caption", "text", "label", "kicker", "prefix", "suffix", "note", "big", "small", "unit", "question", "sub", "end_label", "button"} or key == "lines":
                out.append(obj)
        elif isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, k)
        elif isinstance(obj, list):
            for v in obj:
                walk(v, key)

    walk(vis)
    return out


def numbers_in(text: str) -> list[str]:
    return [m.group(0).rstrip(",").replace(",", "") for m in NUMBER_RE.finditer(text)]


def word_count(piece: Piece) -> int:
    return sum(len(s.say.split()) for s in piece.segments)

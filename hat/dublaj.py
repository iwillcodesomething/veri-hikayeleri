"""V11: çok dilli dublaj (ayrı dilde ses kanalı) — yerel, açık lisanslı ses motorlarıyla.

Çeviriyi üretim oturumu yazar (V5 biçimi, `projects/<id>/translations/<dil>.yaml`); rakam kapısından geçmeyen dil
dublajlanmaz. Görüntü İngilizce anlatımın zamanına göre kesildiği için her bölümün çevirisi o bölümün İngilizce
başladığı anda başlar ve bir sonraki bölümden önce biter: uzun gelirse önce motorun kendi hızıyla, gerekirse
perdesi korunarak (ffmpeg atempo) sıkıştırılır. Müzik ve efektler İngilizce sürümle birebir aynıdır (kod üretir).

Çıktılar (paket klasörüne):
  <anahtar>-dublaj.<dil>.m4a     Studio → Diller → Dublaj için ses kanalı (videoyla aynı uzunluk)
  <anahtar>-altyazi.<dil>.srt    dublajla eş zamanlı çeviri altyazısı (V5'in yaklaşık zamanlamasının yerine)
  dublaj-raporu.md / .json       dil başına motor, sıkıştırma, süre farkı, (isteğe bağlı) konuşma tanıma denetimi

Ses kanalı herkese açık API ile eklenemez (YouTube Data API'de yok); docs/DUBLAJ.md'deki Studio adımlarıyla eklenir.

Motorlar ve lisanslar (KARARLAR.md):
  Kokoro-82M (Apache-2.0)                 es, pt, fr, hi
  Piper sesleri (CC0)                     de (thorsten), ja (kokoro veri kümesi)
  Chatterbox Multilingual (MIT)           ru, ar, tr, id (Malayca modeliyle; Endonezce ayrı model yok)
  (Chatterbox Hintçede rakamlı cümlelerde bozuk ses üretti: Hintçe Kokoro'da.)
Chatterbox CPU'da yavaştır (gerçek sürenin ~5 katı): uzun videolarda .github/workflows/dublaj.yml her dili ayrı
işte paralel üretir.
Ticari kullanıma kapalı (NC) hiçbir ses kullanılmaz.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

from . import config
from .ceviri import LANGS, load_translations, check, split_sentences

SENT_GAP = 0.10       # cümleler arası sessizlik
SAFETY = 0.12         # bir sonraki bölümün sesinden önce boş kalan pay
ENGINE_MAX_SPEED = 1.2    # motorun kendi hızıyla en fazla
STRETCH_MAX = 1.3         # toplam sıkıştırma sınırı (dinlenebilir hız)
DRIFT_MAX = 0.6           # bir bölüm sonraki bölümün görüntüsüne en fazla bu kadar taşabilir; üstü "çeviri uzun"
NEXT_GAP = 0.06           # taşma olursa sonraki bölüm en erken önceki sesten bu kadar sonra başlar
DUR_TOL = 0.25            # ses kanalı ile video arasındaki en büyük süre farkı (sn)

PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"


@dataclass(frozen=True)
class Voice:
    engine: str           # kokoro | piper | chatterbox
    name: str             # Kokoro sesi, Piper model yolu ya da Chatterbox dil kimliği
    code: str = ""        # Kokoro dil kodu
    license: str = ""


VOICES: dict[str, Voice] = {
    "es": Voice("kokoro", "em_alex", "es", "Apache-2.0 (Kokoro-82M)"),
    "pt": Voice("kokoro", "pm_alex", "pt-br", "Apache-2.0 (Kokoro-82M)"),
    "fr": Voice("kokoro", "ff_siwis", "fr-fr", "Apache-2.0 (Kokoro-82M)"),
    "de": Voice("piper", "de/de_DE/thorsten/high/de_DE-thorsten-high", "", "CC0 (Thorsten-Voice) / Piper MIT"),
    "ja": Voice("piper", "ja/ja_JP/kokoro/medium/ja_JP-kokoro-medium", "", "CC0 (Kokoro Speech Dataset) / Piper MIT"),
    "hi": Voice("kokoro", "hm_omega", "hi", "Apache-2.0 (Kokoro-82M)"),
    "ru": Voice("chatterbox", "ru", "", "MIT (Chatterbox Multilingual)"),
    "ar": Voice("chatterbox", "ar", "", "MIT (Chatterbox Multilingual)"),
    "tr": Voice("chatterbox", "tr", "", "MIT (Chatterbox Multilingual)"),
    "id": Voice("chatterbox", "ms", "", "MIT (Chatterbox Multilingual, Malayca modeli)"),
}
DEFAULT_LANGS = list(VOICES)

# Chatterbox rakamları kendisi okumaz: konuşma metninde rakamlar sözcüğe çevrilir (altyazı rakamlı kalır).
DECIMAL_WORD = {"tr": "virgül", "id": "koma", "ar": "فاصلة", "ru": None}
_TR_WORDS = sorted("sıfır bir iki üç dört beş altı yedi sekiz dokuz on yirmi otuz kırk elli altmış yetmiş seksen "
                   "doksan yüz bin milyon milyar".split(), key=len, reverse=True)


def _tr_space(s: str) -> str:
    """num2words Türkçeyi bitişik yazar (ikibinseksendört); ses motoru için sözcüklere ayrılır."""
    out, i = [], 0
    while i < len(s):
        for w in _TR_WORDS:
            if s.startswith(w, i):
                out.append(w)
                i += len(w)
                break
        else:
            if s[i] != " ":
                out.append(s[i])
            i += 1
    return " ".join(out)


def spoken_numbers(text: str, lang: str) -> str:
    from num2words import num2words
    comma = lang in ("tr", "id", "ru")

    def words(n: int) -> str:
        w = num2words(n, lang=lang)
        return _tr_space(w) if lang == "tr" else w

    def rep(m: re.Match) -> str:
        t = re.sub(r"[ \u00a0\u202f]", "", m.group(0))
        t = t.replace(".", "") if comma else t.replace(",", "")
        parts = t.split("," if comma else ".")
        if len(parts) == 2 and parts[1]:
            if DECIMAL_WORD.get(lang) is None:
                return num2words(float(f"{parts[0]}.{parts[1]}"), lang=lang)
            return f"{words(int(parts[0]))} {DECIMAL_WORD[lang]} {words(int(parts[1]))}"
        return words(int(parts[0]))
    return re.sub(r"\d(?:[\d.,]|[ \u00a0\u202f](?=\d{3}(?!\d)))*\d|\d", rep, text)


# ---------------------------------------------------------------- ses motorları

def _resample(a: np.ndarray, sr: int, target: int) -> np.ndarray:
    if sr == target:
        return a.astype(np.float32)
    try:
        from math import gcd

        from scipy.signal import resample_poly
        g = gcd(sr, target)
        return resample_poly(a, target // g, sr // g).astype(np.float32)
    except ImportError:
        n = int(round(len(a) * target / sr))
        return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def _download(url: str, target: Path) -> Path:
    import urllib.request
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=600) as r, open(tmp, "wb") as out:
        shutil.copyfileobj(r, out, 1 << 20)
    tmp.replace(target)
    return target


@lru_cache(maxsize=None)
def _piper(path: str):
    from piper import PiperVoice
    local = config.MODELS_DIR / "piper" / Path(path).name
    _download(PIPER_BASE + path + ".onnx.json", local.with_suffix(".onnx.json"))
    _download(PIPER_BASE + path + ".onnx", local.with_suffix(".onnx"))
    return PiperVoice.load(str(local.with_suffix(".onnx")))


@lru_cache(maxsize=1)
def _chatterbox():
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    return ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")


def reference_voice(project) -> Path:
    """Chatterbox'a kanalın İngilizce anlatıcısını örnek verir: bütün dillerde aynı 'Curvelore sesi'."""
    from .tts import _engine
    out = config.CACHE_DIR / "dublaj" / f"ref-{project.voice}.wav"
    if not out.exists():
        text = ("The world is getting older, and faster than most people think. In nineteen sixty, a woman in South "
                "Korea had six children on average. Today the number is below one, the lowest of any country.")
        a, sr = _engine().create(text, voice=project.voice, speed=1.0, lang="en-us")
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(out, np.asarray(a, np.float32), sr)
    return out


def synth(text: str, lang: str, speed: float = 1.0, ref: Path | None = None) -> np.ndarray:
    """Bir cümle → config.AUDIO_RATE'te mono float32. Önbellekli."""
    v = VOICES[lang]
    key = hashlib.sha1(f"{v}|{speed:.3f}|{ref.name if ref else ''}|{text}".encode()).hexdigest()
    cache = config.CACHE_DIR / "dublaj" / lang / f"{key}.wav"
    if cache.exists():
        return sf.read(cache, dtype="float32")[0]
    if v.engine == "kokoro":
        from .tts import _engine
        a, sr = _engine().create(text, voice=v.name, speed=speed, lang=v.code)
    elif v.engine == "piper":
        from piper import SynthesisConfig
        pv = _piper(v.name)
        chunks = [c.audio_float_array for c in pv.synthesize(text, syn_config=SynthesisConfig(length_scale=1 / speed))]
        a, sr = np.concatenate(chunks) if chunks else np.zeros(1, np.float32), pv.config.sample_rate
    elif v.engine == "chatterbox":
        import torch
        m = _chatterbox()
        said = spoken_numbers(text, lang) if lang in DECIMAL_WORD else text
        # Chatterbox ara sıra takılıp uzun, anlamsız ses üretir: beklenenin çok üstündeyse başka tohumla yeniden
        best = None
        for attempt in range(3):
            torch.manual_seed(int(key[:8], 16) + attempt)
            w = m.generate(said, language_id=v.name, audio_prompt_path=str(ref) if ref else None)
            cand = w.squeeze(0).cpu().numpy()
            if best is None or len(cand) < len(best):
                best = cand
            if len(cand) / m.sr <= 0.11 * len(said) + 1.5:
                break
        a, sr = best, m.sr
    else:
        raise ValueError(v.engine)
    from .tts import _trim
    a = _trim(_resample(np.asarray(a, np.float32), sr, config.AUDIO_RATE))
    if v.engine == "chatterbox":
        a = tighten(a)
    cache.parent.mkdir(parents=True, exist_ok=True)
    sf.write(cache, a, config.AUDIO_RATE)
    return a


def tighten(a: np.ndarray, sr: int = config.AUDIO_RATE, max_pause: float = 0.16, thresh: float = 0.008) -> np.ndarray:
    """Cümle içindeki uzun duraklamaları `max_pause`'a indirir, baştaki/sondaki sessizliği atar (Chatterbox
    bazen 0,3–1 sn duraklar; Short'larda bu süre çeviriye lazım)."""
    if len(a) < sr // 10:
        return a
    win = max(1, int(0.02 * sr))
    env = np.convolve(np.abs(a), np.ones(win) / win, "same")
    loud = env > thresh
    idx = np.flatnonzero(loud)
    if idx.size == 0:
        return a
    pad = int(0.03 * sr)
    a, loud = a[max(0, idx[0] - pad): idx[-1] + pad], loud[max(0, idx[0] - pad): idx[-1] + pad]
    keep = np.ones(len(a), bool)
    edges = np.flatnonzero(np.diff(loud.astype(np.int8)))
    starts = edges[~loud[edges]] + 1 if len(edges) else []
    limit = int(max_pause * sr)
    for st in starts:
        en = st
        while en < len(loud) and not loud[en]:
            en += 1
        if en - st > limit and en < len(loud):
            cut0 = st + limit // 2
            keep[cut0: en - limit // 2] = False
    return a[keep]


def stretch(a: np.ndarray, factor: float) -> np.ndarray:
    """Perdeyi koruyarak hızlandırır (ffmpeg atempo). factor > 1 → kısalır."""
    if abs(factor - 1) < 0.005 or len(a) == 0:
        return a
    ff = shutil.which("ffmpeg") or "ffmpeg"
    filt = []
    f = factor
    while f > 2.0:
        filt.append("atempo=2.0")
        f /= 2.0
    filt.append(f"atempo={f:.4f}")
    p = subprocess.run([ff, "-v", "error", "-f", "f32le", "-ar", str(config.AUDIO_RATE), "-ac", "1", "-i", "-",
                        "-af", ",".join(filt), "-f", "f32le", "-"], input=a.astype(np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


# ---------------------------------------------------------------- yerleştirme

@dataclass
class Slot:
    seg_id: str
    start: float          # İngilizce bölümün ilk cümlesinin başladığı an
    limit: float          # bu bölümün sesi en geç burada bitmeli
    text: str | None      # çeviri (None: bu bölüm İngilizce ses kaydı, olduğu gibi kalır)
    original: np.ndarray | None = None


@dataclass
class Placed:
    seg_id: str
    start: float
    sentences: list[tuple[str, float, float]]   # (metin, başlangıç, bitiş)
    audio: np.ndarray
    speed: float           # motor hızı
    stretch: float         # ek atempo
    overflow: float        # sınırdan taşan saniye (0 = sığdı)
    raw: float = 0.0       # normal hızda konuşma süresi
    room: float = 0.0      # bölümün İngilizce yeri


def slots_from_timings(piece, timings, duration: float, texts: dict[str, str], tail: float = 1.1) -> list[Slot]:
    out = []
    for k, (seg, tm) in enumerate(zip(piece.segments, timings)):
        start = tm.lines[0].start if tm.lines else tm.start
        if k + 1 < len(timings) and timings[k + 1].lines:
            limit = timings[k + 1].lines[0].start - SAFETY
        else:
            limit = duration - max(0.3, tail - 0.5)
        if seg.visual.get("audio_file"):
            out.append(Slot(seg.id, start, limit, None))
        else:
            out.append(Slot(seg.id, start, limit, texts.get(seg.id)))
    return out


def fit(slot: Slot, lang: str, synth_fn, sr: int = config.AUDIO_RATE) -> Placed:
    """Bölümün çevirisini seslendirir ve zaman aralığına sığdırır (gerekirse hızlandırır; sığmayan kısım taşma)."""
    sents = split_sentences(slot.text or "")
    room = max(0.3, slot.limit - slot.start)

    def render(speed: float) -> tuple[list[np.ndarray], float]:
        parts = [synth_fn(s, speed) for s in sents]
        return parts, sum(len(p) for p in parts) / sr + SENT_GAP * max(0, len(parts) - 1)

    speed = 1.0
    parts, total = render(speed)
    raw = total
    if total > room and VOICES[lang].engine != "chatterbox":
        speed = min(ENGINE_MAX_SPEED, total / room * 1.02)
        parts, total = render(speed)
    extra = 1.0
    if total > room:
        extra = min(STRETCH_MAX / speed, total / room * 1.01)
        parts = [stretch(p, extra) for p in parts]
        total = sum(len(p) for p in parts) / sr + SENT_GAP * max(0, len(parts) - 1)
    chunks, lines, t = [], [], slot.start
    for i, (s, p) in enumerate(zip(sents, parts)):
        d = len(p) / sr
        lines.append((s, t, t + d))
        chunks.append(p)
        t += d
        if i < len(parts) - 1:
            chunks.append(np.zeros(int(SENT_GAP * sr), np.float32))
            t += SENT_GAP
    audio = np.concatenate(chunks) if chunks else np.zeros(0, np.float32)
    return Placed(slot.seg_id, slot.start, lines, audio, speed, extra, max(0.0, total - room), raw, room)


def assemble(placed: list[Placed], duration: float, sr: int = config.AUDIO_RATE) -> np.ndarray:
    track = np.zeros(int(round(duration * sr)), np.float32)
    for p in placed:
        i = int(round(p.start * sr))
        seg = p.audio[: max(0, len(track) - i)]
        track[i:i + len(seg)] += seg
    return track


# ---------------------------------------------------------------- sürüm üretimi

@dataclass
class DubResult:
    key: str
    lang: str
    ok: bool
    audio: Path | None = None
    srt: Path | None = None
    preview: Path | None = None
    max_speed: float = 1.0
    overflow: list[str] = field(default_factory=list)
    duration: float = 0.0
    video_duration: float | None = None
    problems: list[str] = field(default_factory=list)
    cer: float | None = None
    budget: list[dict] = field(default_factory=list)   # kısaltılması gereken bölümler: hedef karakter sayısı


def english_timings(project, piece, render_dir: Path | None):
    """Üretimde yazılan zamanlama dosyası varsa onu, yoksa İngilizce anlatımı (önbellekli) yeniden hesaplar."""
    from .tts import Line, SegmentAudio
    f = (render_dir / f"{piece.id}.zamanlama.json") if render_dir else None
    if f and f.is_file():
        raw = json.loads(f.read_text(encoding="utf-8"))
        tms = [SegmentAudio(s["id"], s["start"], s["end"], [Line(*ln) for ln in s["lines"]]) for s in raw["segments"]]
        return tms, float(raw["duration"])
    from .v2.render import narrate
    speed = project.speed if piece.kind == "short" else float(project.raw.get("long_speed", project.speed))
    track, tms = narrate(piece, project.voice, speed)
    return tms, len(track) / config.AUDIO_RATE


def mix(project, piece, voice_track: np.ndarray, timings, duration: float, out_wav: Path) -> None:
    from .render import loudnorm
    from .v2.render import music_kwargs, sfx_events
    from .v2 import audio
    voice_mix = voice_track if project.raw.get("voice_chain") is False else audio.process_voice(voice_track,
                                                                                               config.AUDIO_RATE)
    mixed, _ = audio.mix_with_stats(voice_mix, config.AUDIO_RATE, duration, sfx_events(piece, timings, project),
                                    music_kw=music_kwargs(project, piece, timings),
                                    music_db=float(project.raw.get("music_db", -17)))
    tmp = out_wav.with_suffix(".ham.wav")
    sf.write(tmp, mixed, audio.SR)
    loudnorm(tmp, out_wav)
    tmp.unlink(missing_ok=True)


def _probe_duration(path: Path) -> float | None:
    ff = shutil.which("ffprobe")
    if not ff or not path.is_file():
        return None
    p = subprocess.run([ff, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except ValueError:
        return None


def _srt(placed: list[Placed], lang: str) -> str:
    from .ceviri import CUE_CHARS, CUE_CHARS_CJK, SCALED, _chunks
    from .subtitles import _ts, _two_lines
    out, n = [], 0
    for p in placed:
        for text, a, b in p.sentences:
            parts = _chunks(text, CUE_CHARS_CJK if lang in SCALED else CUE_CHARS)
            total = sum(len(x) for x in parts) or 1
            t = a
            for x in parts:
                d = (b - a) * len(x) / total
                n += 1
                out.append(f"{n}\n{_ts(t)} --> {_ts(t + d - 0.02)}\n{_two_lines(x)}\n")
                t += d
    return "\n".join(out)


def _texts_for(tr: dict, piece) -> dict[str, str] | None:
    if piece.kind == "long":
        texts = tr.get("long") or {}
    else:
        texts = ((tr.get("shorts") or {}).get(piece.id) or {}).get("segs") or {}
    needed = [s.id for s in piece.segments if not s.visual.get("audio_file")]
    return texts if needed and all(texts.get(i) for i in needed) else None


def dub_piece(project, piece, lang: str, folder: Path, key: str, render_dir: Path | None = None,
              preview: bool = False, synth_fn=None, timings=None) -> DubResult:
    res = DubResult(key, lang, ok=False)
    tr = load_translations(project).get(lang)
    if not tr:
        res.problems.append("çeviri dosyası yok")
        return res
    c = check(project, lang, tr)
    if any("rakamlar tutmuyor" in p or "başlık:" in p for p in c.problems):
        res.problems += c.problems
        return res
    texts = _texts_for(tr, piece)
    if texts is None:
        res.problems.append("bu parçanın bütün bölümleri çevrilmemiş")
        return res
    if timings is None:
        timings, duration = english_timings(project, piece, render_dir)
    else:
        timings, duration = timings
    ref = reference_voice(project) if VOICES[lang].engine == "chatterbox" and synth_fn is None else None
    fn = synth_fn or (lambda s, sp: synth(s, lang, sp, ref))
    placed = []
    from .v2.render import load_voice
    cursor = 0.0
    for slot in slots_from_timings(piece, timings, duration, texts):
        room0 = max(0.3, slot.limit - slot.start)   # İngilizcenin bu bölüme ayırdığı yer (taşmadan bağımsız)
        slot.start = max(slot.start, cursor + NEXT_GAP) if placed else slot.start
        if slot.text is None:   # Ekrem'in kendi ses kaydı (Format V3 girişi): her dilde olduğu gibi kalır
            seg = next(s for s in piece.segments if s.id == slot.seg_id)
            a = load_voice(seg.visual["audio_file"], config.AUDIO_RATE)
            placed.append(Placed(slot.seg_id, slot.start, [], a, 1.0, 1.0, 0.0))
            cursor = slot.start + len(a) / config.AUDIO_RATE
            continue
        p = fit(slot, lang, fn)
        placed.append(p)
        if p.raw > room0 * STRETCH_MAX and slot.text:
            res.budget.append({"bolum": slot.seg_id, "metin": slot.text, "karakter": len(slot.text),
                               "hedef_karakter": int(len(slot.text) * room0 * STRETCH_MAX / p.raw * 0.95)})
        cursor = slot.start + len(p.audio) / config.AUDIO_RATE
        if p.overflow > DRIFT_MAX:
            res.overflow.append(f"{slot.seg_id} (+{p.overflow:.1f} sn)")
    last_end = cursor
    if last_end > duration - 0.05:
        res.overflow.append(f"son bölüm videonun sonunu geçiyor ({last_end - duration + 0.05:+.1f} sn)")
    res.max_speed = round(max((p.speed * p.stretch for p in placed), default=1.0), 3)
    track = assemble(placed, duration)
    folder.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f"dublaj-{lang}-", dir=folder))
    try:
        wav = work / "dub.wav"
        mix(project, piece, track, timings, duration, wav)
        out = folder / f"{key}-dublaj.{lang}.m4a"
        subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "aac",
                        "-b:a", "192k", "-metadata:s:a:0", f"language={lang}", str(out)], check=True)
        res.audio = out
        res.duration = _probe_duration(out) or duration
        srt = folder / f"{key}-altyazi.{lang}.srt"
        srt.write_text(_srt(placed, lang), encoding="utf-8")
        res.srt = srt
        video = next((v for v in (folder / f"{key}.mp4", folder / "render" / f"{key}.mp4") if v.is_file()), None)
        if video:
            res.video_duration = _probe_duration(video)
            if res.video_duration and abs(res.video_duration - res.duration) > DUR_TOL:
                res.problems.append(f"süre farkı {res.duration - res.video_duration:+.2f} sn (video "
                                    f"{res.video_duration:.2f} sn)")
            if preview:
                pv = folder / f"{key}-dublaj-{lang}-onizleme.mp4"
                subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-y", "-v", "error", "-i", str(video), "-i",
                                str(out), "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest",
                                "-movflags", "+faststart", str(pv)], check=True)
                res.preview = pv
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if res.overflow:
        hint = ", ".join(f"{b['bolum']} ≤{b['hedef_karakter']}" for b in res.budget)
        res.problems.append("çeviri uzun: " + ", ".join(res.overflow) + " — kısaltın" + (f" (hedef karakter: {hint})"
                                                                                       if hint else ""))
    res.ok = not res.problems
    return res


# ---------------------------------------------------------------- konuşma tanıma denetimi (isteğe bağlı)

def _norm(s: str) -> str:
    import unicodedata
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s.lower()))


def cer(ref: str, hyp: str) -> float:
    a, b = _norm(ref), _norm(hyp)
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, d[0] = d[:], i
        for j, cb in enumerate(b, 1):
            d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (ca != cb))
    return d[-1] / max(1, len(a))


def asr_check(audio: Path, text: str, lang: str, model: str = "small", seconds: float = 60.0) -> float | None:
    """faster-whisper (MIT) ile ilk `seconds` saniyeyi yazıya döker; karakter hata oranı (rakamlar sözcüğe çevrilir)."""
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return None
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    a, sr = sf.read(audio, dtype="float32") if audio.suffix == ".wav" else _decode(audio)
    a = a.mean(1) if a.ndim > 1 else a
    a = _resample(a[: int(seconds * sr)], sr, 16000)
    m = _whisper(model)
    hyp = " ".join(s.text for s in m.transcribe(a, language=lang, beam_size=1)[0])
    ref = text
    if lang in DECIMAL_WORD:
        ref, hyp = spoken_numbers(ref, lang), spoken_numbers(hyp, lang)
    n = len(_norm(hyp))
    return round(cer(_norm(ref)[: int(n * 1.05) + 1], hyp), 3) if n else 1.0

def _decode(path: Path) -> tuple[np.ndarray, int]:
    p = subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000",
                        "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy(), 16000


@lru_cache(maxsize=1)
def _whisper(model: str):
    from faster_whisper import WhisperModel
    return WhisperModel(model, device="cpu", compute_type="int8")


# ---------------------------------------------------------------- komut

def render_markdown(project, results: list[DubResult]) -> str:
    lines = [f"# Dublaj raporu: {project.id}", "",
             "| Parça | Dil | Motor | Durum | En yüksek hız | Süre (sn) | Tanıma hata oranı |", "|---|---|---|---|---|---|---|"]
    for r in results:
        v = VOICES.get(r.lang)
        state = "✅" if r.ok else "❌ " + "; ".join(r.problems)[:160]
        c = "-" if r.cer is None else f"%{r.cer * 100:.0f}"
        lines.append(f"| {r.key} | {LANGS.get(r.lang, r.lang)} ({r.lang}) | {v.engine if v else '-'} | {state} | "
                     f"×{r.max_speed:.2f} | {r.duration:.1f} | {c} |")
    lines += ["", "Ses kanalları Studio'dan eklenir: docs/DUBLAJ.md. Altyazı ve yerel başlık/açıklama yayın aracıyla "
              "(yeni video) ya da `python -m hat yerellestir` ile (yayımlanmış video) gider.", ""]
    return "\n".join(lines)


def calistir(proje: str, diller: list[str] | None = None, dizin: str | None = None, yalniz: str | None = None,
             anahtar: list[str] | None = None, onizleme: bool = False, denetle: bool = False) -> int:
    from .script import load_project
    project = load_project(proje)
    folder = Path(dizin) if dizin else config.BUILD_DIR / project.id
    render_dir = folder / "render" if (folder / "render").is_dir() else None
    keymap = dict(a.split("=", 1) for a in (anahtar or []))
    langs = diller or [lng for lng in DEFAULT_LANGS if lng in load_translations(project)]
    results = []
    pieces = [p for p in project.pieces() if yalniz in (None, p.id, p.kind, keymap.get(p.id))]
    for piece in pieces:
        key = keymap.get(piece.id, "uzun-video" if piece.kind == "long" else piece.id)
        timings = english_timings(project, piece, render_dir)
        for lang in langs:
            if lang not in VOICES:
                print(f"{lang}: ses motoru tanımlı değil, atlandı")
                continue
            print(f"{key} → {lang} ({VOICES[lang].engine}) …", flush=True)
            r = dub_piece(project, piece, lang, folder, key, render_dir, preview=onizleme, timings=timings)
            if denetle and r.audio:
                text = " ".join((_texts_for(load_translations(project)[lang], piece) or {}).get(s.id, "")
                                for s in piece.segments)
                r.cer = asr_check(r.audio, text, lang)
            print(("  ✅ " if r.ok else "  ❌ ") + (", ".join(r.problems) or f"{r.duration:.1f} sn, ×{r.max_speed}"),
                  flush=True)
            results.append(r)
    md = render_markdown(project, results)
    (folder / "dublaj-raporu.md").write_text(md, encoding="utf-8")
    (folder / "dublaj-raporu.json").write_text(json.dumps(
        [{k: (str(v) if isinstance(v, Path) else v) for k, v in r.__dict__.items()} for r in results],
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(md)
    return 0 if all(r.ok for r in results) else 1

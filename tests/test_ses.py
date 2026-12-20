"""V7 ses kalitesi: kendiliğinden derinleşen kısma, anlatım zinciri, yeni efektler."""
from __future__ import annotations

import shutil

import numpy as np
import pytest

from hat.v2 import audio


def speechy(seconds=6.0, sr=24000):
    """Konuşmaya benzer sinyal: 0,4 sn ses + 0,2 sn sessizlik, sesli kısımda harmonikler."""
    t = np.arange(int(seconds * sr)) / sr
    on = ((t % 0.6) < 0.4).astype(float)
    x = sum(np.sin(2 * np.pi * f * t) / k for k, f in enumerate((180, 360, 540, 2600), 1)) * on * 0.3
    return x.astype(np.float32)


def test_new_sfx_kinds_render():
    for kind in ("pop", "chime", "swell", "count"):
        s = audio.sfx(kind)
        assert s.shape[1] == 2 and 0 < np.abs(s).max() < 1 and kind in audio.SFX_LEVEL


def test_auto_duck_keeps_music_12db_below_voice():
    v = speechy()
    # çok yüksek müzik isteği: kısma kendiliğinden derinleşmeli
    out, st = audio.mix_with_stats(v, 24000, 6.0, [], music_kw={"bpm": 100}, music_db=-3.0, duck_db=-2.0)
    assert st["ek_kisma_db"] > 0
    assert st["anlatim_muzik_farki_db"] >= audio.MIN_GAP_DB - 0.05
    assert out.shape == (6 * audio.SR, 2) and np.abs(out).max() <= 0.981
    _, normal = audio.mix_with_stats(v, 24000, 6.0, [], music_db=-17.0)
    assert normal["ek_kisma_db"] == 0.0 and normal["anlatim_muzik_farki_db"] >= 12


def test_mix_is_still_backward_compatible():
    v = speechy(2.0)
    a = audio.mix(v, 24000, 2.0, [(0.5, "pop")])
    assert a.shape == (2 * audio.SR, 2)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_voice_chain_keeps_length_and_cuts_rumble():
    sr = 24000
    t = np.arange(sr * 2) / sr
    rumble = 0.4 * np.sin(2 * np.pi * 30 * t)
    x = (speechy(2.0) + rumble).astype(np.float32)
    y = audio.process_voice(x, sr)
    assert len(y) == len(x) and np.abs(y).max() <= 0.951

    def band(sig, lo, hi):
        f = np.fft.rfftfreq(len(sig), 1 / sr)
        S = np.abs(np.fft.rfft(sig))
        return S[(f >= lo) & (f < hi)].sum()
    # 30 Hz uğultunun konuşma bandına oranı belirgin düşer
    assert band(y, 20, 45) / band(y, 150, 700) < 0.5 * band(x, 20, 45) / band(x, 150, 700)


def test_voice_chain_falls_back_without_ffmpeg(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    x = speechy(0.5)
    assert audio.process_voice(x, 24000) is x

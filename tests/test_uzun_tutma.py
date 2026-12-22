"""V15 uzun video tutma: altyazı kuralları (ana rakam ≤ 30 sn, 75–105 sn yeniden kanca) ve ölçüm kararı."""
from __future__ import annotations

from hat import olcum, uzun_tutma as U
from hat.quality import Gate


def srt(cues):
    out = []
    for i, (a, text) in enumerate(cues, 1):
        def ts(x):
            return f"00:{int(x // 60):02d}:{int(x % 60):02d},{int(round((x % 1) * 1000)):03d}"
        out.append(f"{i}\n{ts(a)} --> {ts(a + 3)}\n{text}\n")
    return "\n".join(out)


GOOD = srt([(0.5, "America spends $12,434 per person on health."), (6, "Yet 45 countries live longer."),
            (40, "Japan spends a third."), (88, "But here's the part nobody expects."), (120, "End.")])
BAD = srt([(0.5, "America spends $12,434 per person."), (40, "Then 45 countries."), (88, "Japan spends a third."),
           (120, "End.")])
TITLE = "45 Countries Outlive America While Spending Less"


def test_rules_pass_and_fail():
    assert all(r["ok"] for r in U.check_srt(GOOD, TITLE))
    bad = U.check_srt(BAD, TITLE)
    assert not bad[0]["ok"] and "12434" in bad[0]["ayrinti"]
    assert not bad[1]["ok"] and "Örnek" in bad[1]["ayrinti"]


def test_question_counts_as_rehook_and_no_number_title():
    s = srt([(1, "In 2084 it stops."), (80, "So why does it keep growing?")])
    assert all(r["ok"] for r in U.check_srt(s, "The Day Earth Stops Growing"))
    s = srt([(1, "It stops."), (50, "x")])
    r = U.check_srt(s, "The Day Earth Stops Growing")
    assert not r[0]["ok"] and "hiç rakam" in r[0]["ayrinti"] and "altyazı yok" in r[1]["ayrinti"]


def test_main_number_formats():
    assert U.main_number("$672 vs $12,434: who lives longer?") == "672"
    assert U.main_number("US health spending: 2.7x since 2000") == "2.7"
    assert U.main_number("No digits") is None


def test_gate_entries_are_warnings_only():
    g = Gate()
    U.gate_checks(g, TITLE, BAD)
    assert len(g.checks) == 2 and g.ok and all(c.warn_only and not c.ok for c in g.checks)
    assert "⚠️" in g.markdown()


def test_check_package(tmp_path):
    (tmp_path / "uzun-video.mp4").write_bytes(b"0")
    (tmp_path / "uzun-video-altyazi.en.srt").write_text(BAD)
    (tmp_path / "uzun-video-yukleme-metni.txt").write_text(f"BAŞLIK\n{TITLE}\n\nAÇIKLAMA\nx\n")
    ok, text = U.check_package(tmp_path)
    assert not ok and text.count("EKSİK") == 2
    (tmp_path / "uzun-video-altyazi.en.srt").write_text(GOOD)
    assert U.check_package(tmp_path)[0]


def lrow(i, pct, views=300, day="2026-12-24"):
    return {"id": f"L{i}", "baslik": f"Long {i}", "yayin": day, "gizlilik": "public", "tur": "long", "sure_sn": 600,
            "views": views, "averageViewPercentage": pct}


def curve(i, k30, k90):
    # 600 sn: 30 sn = oran 0,05; 90 sn = 0,15
    return {"id": f"L{i}", "duration": 600, "points": [[0.0, 1.0, None], [0.05, k30, None], [0.15, k90, None],
                                                         [1.0, 0.05, None]]}


def rep(rows):
    return {"donem": ["2026-12-21", "2027-01-17"], "videolar": rows}


def test_measure_insufficient_and_target():
    res = U.measure(rep([lrow(1, 30), lrow(2, 20, views=10), lrow(3, 30, day="2027-01-15")]))
    assert res["karar"] == olcum.VERI_YETERSIZ and res["ozet"]["n"] == 1 and res["notlar"]
    assert U.measure(rep([lrow(1, 27), lrow(2, 26)]))["karar"] == "SÜRDÜR"


def test_measure_points_to_the_weak_spot():
    rows = [lrow(1, 18), lrow(2, 20)]
    assert U.measure(rep(rows))["karar"] == "HEDEFİN ALTINDA"
    assert U.measure(rep(rows), {"videolar": [curve(1, 0.4, 0.3), curve(2, 0.45, 0.35)]})["karar"] == "AÇILIŞI DÜZELT"
    assert U.measure(rep(rows), {"videolar": [curve(1, 0.7, 0.3), curve(2, 0.7, 0.35)]})["karar"] == "90. SANİYEYİ DÜZELT"
    rows[0]["baslik"] = TITLE
    res = U.measure(rep(rows), {"videolar": [curve(1, 0.7, 0.6), curve(2, 0.7, 0.6)]}, {TITLE: GOOD})
    assert res["karar"] == "ORTAYI DÜZELT"
    assert res["videolar"][0]["v15_kurallari"] is True and res["videolar"][1]["v15_kurallari"] is None
    assert abs(res["videolar"][0]["kalan_90sn"] - 0.6) < 1e-9
    md = U.render_markdown(res)
    assert "%60" in md and "denetlenmedi" in md


# ------------------------------------------------------------------ V19: render öncesi senaryo denetimi

from types import SimpleNamespace  # noqa: E402

from hat.script import Piece, Segment  # noqa: E402


def _piece(pid, kind, title, says):
    return Piece(pid, kind, [Segment(f"s{i}", "hook" if i == 0 else "build", s, {}) for i, s in enumerate(says)],
                 title=title)


def _proj(long, shorts=(), speed=1.0):
    return SimpleNamespace(long=long, shorts=list(shorts), raw={"long_speed": speed, "speed": 1.1})


FILLER = "This sentence has exactly ten words in it for timing. "


def test_estimated_srt_timing():
    p = _piece("x", "long", "T", ["One two three four five six seven eight nine ten.", FILLER])
    cues = U._cues(U.estimated_srt(p, 1.0))
    assert cues[0][0] == 0 and abs(cues[1][0] - 4.0) < 0.01  # 10 kelime / 150 kelime/dk = 4 sn


def test_check_script_long_and_shorts():
    late = ["America spends $12,434 per person.", FILLER * 18, "Then 45 countries.", FILLER,
            "But here's the part nobody expects.", FILLER * 5]
    res = U.check_script(_proj(_piece("long", "long", TITLE, late),
                               [_piece("short-1", "short", "Japan lives 6.6 years longer #shorts",
                                       ["Japan: 6.6 years longer.", "And it spends less."]),
                                _piece("short-2", "short", "US: 2.7x since 2000 #shorts",
                                       ["Since 2000, American health care spending has risen almost every single year.", "It is now 2.7 times higher."])]))
    by = {(r["parca"], r["kural"][:10]): r["ok"] for r in res}
    assert by[("long", "Ana rakam ")] is False
    assert by[("long", "75–105 sn ")] is True     # 2 + 72 + 1,2 + 4 ≈ 79 sn
    assert by[("short-1", "Short başl")] is True and by[("short-2", "Short başl")] is False


def test_script_gate_checks_are_warnings():
    g = Gate()
    U.script_gate_checks(g, _proj(_piece("long", "long", TITLE, ["No numbers here.", FILLER])))
    assert g.ok and len(g.checks) == 2 and all(c.warn_only for c in g.checks)

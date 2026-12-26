"""Uzun videoda uzun cümle: tek cümle 5,2 sn'yi geçerse içinde de çekim değişir."""
from hat.v2.render import LONG_LINE, line_cuts


def shots(text, start, end):
    edges = [start, *line_cuts(text, start, end), end]
    return [b - a for a, b in zip(edges, edges[1:])]


def test_kisa_cumle_bolunmez():
    assert line_cuts("Short, but with a comma.", 2.0, 6.0) == []


def test_her_cekim_sinirin_altinda():
    text = ("In just the 23 years after 2000, the average rose by more than three times as much as in the 150 years "
            "from 1800 to 1950.")
    for dur in (5.3, 7.0, 10.4, 11.0, 16.0):
        s = shots(text, 3.0, 3.0 + dur)
        assert max(s) <= LONG_LINE + 1e-6 and min(s) > 1.0


def test_virgulde_keser():
    text = "Then the other five countries in the data, and a few more."   # virgül ~%71'de
    c = line_cuts(text, 0.0, 7.0)
    assert len(c) == 1 and abs(c[0] - text.index(",") / len(text) * 7.0) < 0.2


def test_etiket_kadrajda_kalir():
    from hat.v2.beats import label_x
    assert label_x(400, "rb", 560, 1080, 24) == 584        # solda taşan etiket sağa kayar
    assert label_x(900, "lb", 300, 1080, 24) == 756        # sağda taşan sola
    assert label_x(900, "rb", 300, 1080, 24) == 900        # sığan yerinde


def test_harita_kodlari_iso():
    from hat.v2.geo import countries
    c = countries()
    assert {"SSD", "PSE", "ESH", "SDN"} <= set(c) and "SDS" not in c


def test_hizli_ortalama_ayni_sonuc():
    import numpy as np
    from hat.v2.audio import _box
    x = np.abs(np.random.default_rng(1).normal(0, 1, 5000))
    for win in (2, 7, 480, 1001):
        assert np.allclose(_box(x, win), np.convolve(x, np.ones(win) / win, mode="same"), atol=1e-9)


def test_animasyon_sahneden_once_biter():
    from types import SimpleNamespace
    from hat.v2.beats import Beat
    assert Beat.anim(SimpleNamespace(spec={"anim": 2.6}), 1.5, 1.7) == 1.5 * 0.8   # kısa sahnede çizgi yarım kalmaz
    assert Beat.anim(SimpleNamespace(spec={"anim": 2.6}), 5.0, 1.7) == 2.6         # sığan süre aynen kalır

"""V20 YPP saat planı: hız, gereken hız, kaldıraçlar, trafik payı, veri yetersizliği."""
from __future__ import annotations

import json

from hat import olcum, saat_plani as S


def lrow(i, views, minutes, length=600):
    return {"id": f"L{i}", "baslik": f"Long {i}", "yayin": "2026-12-24", "tur": "long", "sure_sn": length,
            "views": views, "estimatedMinutesWatched": minutes}


def rep(rows, have=10.0, end="2027-01-17", start="2026-12-21"):
    return {"donem": [start, end], "ypp": {"uzun_saat": have}, "videolar": rows + [
        {"id": "s", "baslik": "s", "tur": "short", "views": 5000, "estimatedMinutesWatched": 3000}]}


def test_no_long_views_is_insufficient_but_need_is_given():
    res = S.plan(rep([lrow(1, 0, 0)]))
    assert res["karar"] == olcum.VERI_YETERSIZ and res["gereken_haftalik_saat"] == round(7990 / 52, 1)
    assert "veri yok" in S.render_markdown(res)


def test_levers():
    # 28 gün = 4 hafta; 2 video × 300 izlenme × 1,5 dk = 900 dk = 15 saat → 3,75 saat/hafta
    res = S.plan(rep([lrow(1, 300, 450), lrow(2, 300, 450)]))
    assert res["haftalik_saat"] == 3.75 and res["karar"] == "HIZLANMALI"
    assert res["tutma_yuzde"] == 15.0 and abs(res["tutma_carpani"] - 25 / 15) < 0.01
    assert res["carpan"] == round(153.7 / 3.75, 1)
    assert "video başına" in res["gerekce"] and "haftada" in res["gerekce"]
    # Short dakikaları sayılmadı
    assert res["izlenen_uzun_video"] == 2


def test_on_track_and_two_reports():
    prev = rep([lrow(1, 1, 1)], have=100.0, end="2027-01-10")
    res = S.plan(rep([lrow(1, 50000, 400000)], have=200.0), prev)
    assert res["karar"] == "YOLDA" and res["ypp_farki_haftalik"] == 100.0


def test_traffic_shares_and_shorts_warning():
    res = S.plan(rep([lrow(1, 300, 450)]), trafik={"SHORTS": 5, "YT_SEARCH": 45, "RELATED_VIDEO": 50})
    assert res["shorts_payi"] == 5.0 and res["trafik"]["Önerilen videolar"] == 50.0
    assert "Full story" in S.render_markdown(res)


def test_traffic_query(monkeypatch):
    import datetime as dt
    from hat.yayin import rapor
    seen = {}

    def fake(c, s, e, m, dimensions=None, filters=None, **k):
        seen.update(dimensions=dimensions, filters=filters)
        return [{"insightTrafficSourceType": "SHORTS", "views": 7}]
    monkeypatch.setattr(rapor, "query", fake)
    out = S.traffic(object(), ["a", "b"], dt.date(2026, 12, 1), dt.date(2026, 12, 28))
    assert out == {"SHORTS": 7} and seen["filters"] == "video==a,b"
    assert S.traffic(object(), [], dt.date(2026, 12, 1), dt.date(2026, 12, 28)) == {}


def test_cli(tmp_path, capsys):
    from hat.cli import main
    (tmp_path / "2027-01-10.json").write_text(json.dumps(rep([lrow(1, 1, 1)], have=5.0, end="2027-01-10")))
    (tmp_path / "2027-01-17.json").write_text(json.dumps(rep([lrow(1, 300, 450)])))
    assert main(["saat-plani", "--rapor", str(tmp_path)]) == 0
    assert "HIZLANMALI" in capsys.readouterr().out
    assert json.loads((tmp_path / "saat-plani.json").read_text())["ypp_farki_haftalik"] == 5.0

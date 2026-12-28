"""V18 4 haftalık karar raporu: gerçek rapor biçimiyle uçtan uca, eksik veri, karar kuralları."""
from __future__ import annotations

import datetime as dt
import json

from hat import karar_raporu as KR, olcum
from hat.yayin import rapor
from test_yayin import FakeGoogle, client


def test_no_report_folder(tmp_path, capsys):
    from hat.cli import main
    assert main(["karar-raporu", "--rapor", str(tmp_path)]) == 3
    assert "VERİ YETERSİZ" in (tmp_path / "karar-raporu.md").read_text()


def test_end_to_end_with_real_report_format(tmp_path):
    """Haftalık rapor aracının gerçek çıktısıyla (sahte Google): rapor yazılır, karar raporu okur."""
    data = rapor.collect(client(FakeGoogle()), days=28, end=dt.date(2027, 1, 17))
    rapor.write_report(data, tmp_path)
    res = KR.build(tmp_path, scores=[], now=dt.date(2027, 1, 19))
    md = KR.render_markdown(res)
    verdicts = dict((a, b) for a, b, _ in res["kararlar"])
    assert verdicts["Kanal"] == "DEĞİŞTİR"                      # sahte kanal 12 abone: +11 < 20
    assert verdicts["YPP (para kazanma)"] == olcum.VERI_YETERSIZ  # tek rapor: hız yok
    assert verdicts["Diller (V16)"] == olcum.VERI_YETERSIZ and "dil-verisi.json yok" in md
    assert "| Kanal | **DEĞİŞTİR** |" in md and "Haftalık hız: veri yok" in md
    assert res["buyume"]["son7_izlenme"] is None and "Son 7 gün izlenme: veri yok" in md  # günlük satırlar eski


def rep(end, hours, subs, gunluk=None, videos=None):
    return {"donem": ["2026-12-21", end], "kanal": {"abone": subs, "toplam_izlenme": 5000, "video_sayisi": 30},
            "ypp": {"uzun_saat": hours, "saat_esik": 8000, "abone": subs, "abone_esik": 1000,
                    "saat_yuzde": round(hours / 80, 1), "abone_yuzde": subs / 10},
            "gunluk": gunluk or [], "videolar": videos or []}


def days(end, n, views, gained=2, lost=0):
    e = dt.date.fromisoformat(end)
    return [{"day": (e - dt.timedelta(days=i)).isoformat(), "views": views[i] if isinstance(views, list) else views,
             "subscribersGained": gained, "subscribersLost": lost} for i in range(n)]


def test_rules_with_two_reports(tmp_path):
    (tmp_path / "2027-01-10.json").write_text(json.dumps(rep("2027-01-10", 10.0, 40)))
    g = days("2027-01-17", 14, [200] * 7 + [100] * 7)
    (tmp_path / "2027-01-17.json").write_text(json.dumps(rep("2027-01-17", 30.0, 130, g)))
    (tmp_path / "dil-verisi.json").write_text(json.dumps({"donem": ["2026-12-21", "2027-01-17"], "videolar": [
        {"id": "a", "baslik": "A", "yayin": "2026-12-01", "tur": "short", "diller": ["es", "de"],
         "ulkeler": {"US": 1900, "MX": 100, "DE": 1}}]}))
    res = KR.build(tmp_path, scores=[])
    v = dict((a, (b, c)) for a, b, c in res["kararlar"])
    assert v["Kanal"][0] == "HIZLANDIR"
    assert res["ypp"]["haftalik_saat"] == 20.0 and res["ypp"]["kalan_hafta"] == 398.5
    assert v["YPP (para kazanma)"][0] == "UZUN VİDEOYA AĞIRLIK VER" and "tahmin" in v["YPP (para kazanma)"][1]
    assert res["buyume"]["degisim_yuzde"] == 100.0 and res["buyume"]["abone_net_28g"] == 28
    assert v["Diller (V16)"][0] == "DİLLERİ DARALT" and "es" in v["Diller (V16)"][1]
    md = KR.render_markdown(res)
    assert "+100.0%" in md and "~398.5 hafta (tahmin)" in md and "/ 8.000" in md


def test_channel_thresholds():
    assert KR.decide_channel({"kanal": {"abone": 30}}, {})[0] == "SÜRDÜR"
    assert KR.decide_channel({"kanal": {}}, {})[0] == olcum.VERI_YETERSIZ
    assert KR.decide_ypp({"durum": {"uzun_saat": 1}, "haftalik_saat": 50, "kalan_hafta": 40})[0] == "SÜRDÜR"
    assert KR.decide_ypp({"durum": {"uzun_saat": 1}, "haftalik_saat": 0.0, "kalan_hafta": None})[0] == \
        "UZUN VİDEOYA AĞIRLIK VER"

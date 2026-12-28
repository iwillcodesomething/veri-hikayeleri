"""YPP eşikleri: 1 Şubat 2027 kuralı (support.google.com/youtube/answer/12843009)."""
import datetime as dt
import json

from hat import ypp
from hat import karar_raporu as KR


def test_thresholds_from_feb_2027():
    assert ypp.reklam_esigi() == {"abone": 1000, "saat": 8000, "short_izlenme": 20_000_000}
    assert ypp.reklam_esigi(dt.date(2027, 2, 1))["saat"] == 8000
    assert ypp.reklam_esigi(dt.date(2027, 1, 31)) == {"abone": 1000, "saat": 4000, "short_izlenme": 10_000_000}
    assert (ypp.FAN_ABONE, ypp.FAN_SAAT, ypp.FAN_SHORT_IZLENME) == (500, 3000, 3_000_000)
    assert ypp.SHORTS_HAVUZU_IZLENME == 10_000_000
    assert ypp.SAAT_YAZI == "8.000" and ypp.ABONE_YAZI == "1.000"


def test_reports_use_new_hour_threshold():
    from hat import panel, saat_plani
    from hat.yayin import rapor
    assert rapor.YPP_HOURS == panel.YPP_HOURS == saat_plani.ESIK_SAAT == 8000
    assert rapor.YPP_SUBS == panel.YPP_SUBS == 1000


def test_old_report_threshold_is_replaced_in_decision_report():
    # Eski haftalık raporlar 4.000 saat yazmıştı: karar raporu hedefi ve yüzdeyi güncel eşikle hesaplar.
    reps = [{"donem": ["2026-12-14", "2026-12-21"], "ypp": {"uzun_saat": 10.0, "saat_esik": 4000}},
            {"donem": ["2026-12-21", "2026-12-28"], "ypp": {"uzun_saat": 30.0, "saat_esik": 4000}}]
    p = KR.ypp_pace(reps)
    assert p["durum"]["saat_esik"] == 8000 and p["durum"]["saat_yuzde"] == 0.4
    assert p["kalan_hafta"] == round((8000 - 30) / 20, 1)
    assert "8.000" in KR.decide_ypp(p)[1]

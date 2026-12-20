"""V10 kanal paneli."""
from __future__ import annotations

import datetime as dt
import json

from hat import panel

REPORT = {"olusturma_utc": "2026-12-28T05:00:00Z", "donem": ["2026-12-01", "2026-12-26"],
          "kanal": {"ad": "Curvelore", "abone": 120, "toplam_izlenme": 9000, "video_sayisi": 12},
          "gunluk": [{"day": f"2026-12-{d:02d}", "views": d * 10, "subscribersGained": 2, "subscribersLost": 1}
                     for d in range(1, 27)],
          "ypp": {"uzun_saat": 412.5, "saat_esik": 4000, "abone": 120, "abone_esik": 1000},
          "videolar": [
              {"tur": "long", "baslik": "45 Countries <Outlive> America", "gizlilik": "public", "yayin": "2026-12-22",
               "views": 900, "averageViewPercentage": 38.0, "tutma": 0.62, "tutma_ilk_sn": 30,
               "estimatedMinutesWatched": 3000},
              {"tur": "short", "baslik": "Next one #shorts", "gizlilik": "private", "yayin": "2026-12-27",
               "yayin_zamani": "2027-01-02T23:00:00Z", "views": 0, "averageViewPercentage": 0}]}


def test_render_full(tmp_path):
    (tmp_path / "2026-12-26.json").write_text(json.dumps(REPORT))
    (tmp_path / "tutma.json").write_text(json.dumps({"kurallar": ["Short kancası: rakamla aç."]}))
    (tmp_path / "radar.json").write_text(json.dumps({"konular": [{"title": "Topic A", "score": 50, "reasons": ["r1"]}]}))
    assert panel.calistir(str(tmp_path)) == 0
    h = (tmp_path / "panel.html").read_text()
    assert "412.5" in h and "eşik 4,000 saat" in h and "dönemde net +26" in h
    assert "&lt;Outlive&gt;" in h and "<Outlive>" not in h                      # başlık kaçışlı
    assert "zamanlanmış · 03.01 02:00" in h and "Short kancası" in h and "Topic A" in h
    assert "http" not in h.split("<main>")[0]                                    # dış kaynak yok
    assert "<svg" in h and "width:10.3%" in h                                    # 412.5/4000


def test_empty_and_status():
    assert "Henüz rapor yok" in panel.render(None)
    now = dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc)
    assert panel.status_of({"gizlilik": "private", "yayin_zamani": "2027-01-02T23:00:00Z"}, now) == "yayında"
    assert panel.sparkline([], []).startswith("<p")

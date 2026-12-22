"""V3 konu radarı: takvim, puan, KONULAR ayrıştırma (çevrimdışı)."""
from __future__ import annotations

import datetime as dt
import json

from hat import radar

KONULAR = """| # | Aile | Başlık (çalışma adı) | Kanca | Rakam | Veri durumu | Kalıp |
|---|---|---|---|---|---|---|
| 1 | health + money | **45 Countries Outlive America While Spending Less** | x | y | harcama eklenecek; yaşam beklentisi ✓ | a |
| 5 | health | **How Long Would You Live If Born Elsewhere?** | x | y | ✓ | a |
| 12 | population | **99 of 195 Countries Stopped Replacing Themselves** | x | y | ✓ | a |
| 3 | tech | **The Internet: 1% to 95% in One Lifetime** | x | y | eklenecek | a |
"""
RADAR = {"aile_agirligi": {"health": 3, "money": 3, "tech": 3, "population": 1},
         "yayinlar": [{"ad": "WPP", "ay": [7], "yillar": "cift", "aile": "population", "fikir": "New UN forecast"}],
         "gunler": [{"ad": "World Population Day", "ay": 7, "gun": 11, "aile": "population",
                     "fikir": "99 of 195 countries stopped replacing themselves"},
                    {"ad": "Tech Day", "ay": 7, "gun": 20, "aile": "tech", "fikir": "Phones everywhere now"}],
         "depolar": {"gapminder_urban": "u"}}


def test_parse_konular():
    t = radar.parse_konular(KONULAR)
    assert [x.source for x in t] == ["KONULAR #1", "KONULAR #5", "KONULAR #12", "KONULAR #3"]
    assert t[0].families == ["health", "money"] and not t[0].data_ready and t[1].data_ready


def test_next_date_even_years():
    assert radar.next_date(dt.date(2027, 1, 1), 7, 15, "cift") == dt.date(2028, 7, 15)
    assert radar.next_date(dt.date(2026, 7, 20), 7, 11) == dt.date(2027, 7, 11)


def test_event_boosts_matching_topic_and_done_topics_dropped(tmp_path):
    done = [{"project": "x", "piece": "x", "kind": "long", "title": "How Long Would You Live If Born Elsewhere?",
             "family": "health"}]
    data = radar.build(dt.date(2027, 7, 1), konular_text=KONULAR, radar=RADAR, done=done,
                       state_path=tmp_path / "s.json", heads={})
    titles = [t["title"] for t in data["konular"]]
    assert "How Long Would You Live If Born Elsewhere?" not in titles
    top = data["konular"][0]
    assert top["title"].startswith("99 of 195") and "World Population Day 10 gün sonra" in "; ".join(top["reasons"])
    assert any(t["source"] == "takvim: Tech Day" for t in data["konular"])
    health = next(t for t in data["konular"] if t["title"].startswith("45 Countries"))
    assert any("bir önceki uzun video da health" in r for r in health["reasons"])
    md = radar.render_markdown(data)
    assert "Öneri sırası" in md and "Çevrimdışı tarama" in md and "Phones everywhere now" in md


def test_changed_repo_bonus_and_state(tmp_path):
    st = tmp_path / "s.json"
    st.write_text(json.dumps({"depolar": {"gapminder_urban": "old"}}))
    data = radar.build(dt.date(2027, 3, 1), konular_text=KONULAR, radar=RADAR, done=[], state_path=st,
                       heads={"gapminder_urban": "new"})
    assert data["degisen"] == ["gapminder_urban"]
    internet = next(t for t in data["konular"] if t["title"].startswith("The Internet"))
    assert any("değişti" in r for r in internet["reasons"])
    radar.save_state(data, st)
    assert json.loads(st.read_text())["depolar"]["gapminder_urban"] == "new"


def test_real_radar_file_loads():
    r = radar.load_radar()
    assert r["yayinlar"] and r["gunler"] and r["depolar"]
    assert radar.upcoming(r, dt.date(2027, 3, 1), 365)


# ------------------------------------------------------------------ V21: aile performansı

def _v21_report():
    rows = []
    for i in range(4):   # energy Short'ları ortancanın 3 katı izleniyor
        rows.append({"baslik": f"E{i} #shorts", "tur": "short", "yayin": "2026-12-20", "views": 3000})
        rows.append({"baslik": f"P{i} #shorts", "tur": "short", "yayin": "2026-12-20", "views": 500})
    rows.append({"baslik": "H0 #shorts", "tur": "short", "yayin": "2026-12-20", "views": 100})
    rows.append({"baslik": "Young #shorts", "tur": "short", "yayin": "2027-01-16", "views": 9000})
    return {"donem": ["2026-12-21", "2027-01-17"], "videolar": rows}


def _v21_done():
    return ([{"title": f"E{i} #shorts", "family": "energy", "kind": "short"} for i in range(4)]
            + [{"title": f"P{i} #shorts", "family": "population", "kind": "short"} for i in range(4)]
            + [{"title": "H0 #shorts", "family": "health", "kind": "short"},
               {"title": "Young #shorts", "family": "health", "kind": "short"}])


def test_family_performance_index_and_clamp():
    from hat import radar
    perf = radar.family_performance(_v21_report(), _v21_done())
    assert set(perf) == {"energy", "population"}          # health: 1 olgun video, eşik 3
    assert perf["energy"]["endeks"] == 6.0 and perf["energy"]["carpan"] == 1.5   # üst sınır
    assert perf["population"]["carpan"] == 1.0                                   # ortanca
    assert radar.family_performance(None, _v21_done()) == {}
    low = _v21_report()
    for r in low["videolar"]:
        if r["baslik"].startswith("P"):
            r["views"] = 50
    low["videolar"] += [{"baslik": f"X{i} #shorts", "tur": "short", "yayin": "2026-12-20", "views": 500}
                        for i in range(3)]
    assert radar.family_performance(low, _v21_done())["population"]["carpan"] == 0.7  # alt sınır


def test_family_performance_changes_ranking():
    from hat import radar
    t1 = radar.Topic("Coal per person", ["energy"], "KONULAR #1")
    t2 = radar.Topic("Wages since 2000", ["money"], "KONULAR #2")
    cfg = {"aile_agirligi": {"energy": 2, "money": 3}}
    base = radar.score([t1, t2], cfg, dt.date(2027, 1, 19), [], [])
    assert base[0].title == "Wages since 2000"
    t1 = radar.Topic("Coal per person", ["energy"], "KONULAR #1")
    t2 = radar.Topic("Wages since 2000", ["money"], "KONULAR #2")
    perf = {"energy": {"n": 4, "endeks": 3.0, "carpan": 1.5}}
    ranked = radar.score([t1, t2], cfg, dt.date(2027, 1, 19), [], [], perf)
    assert ranked[0].title == "Coal per person" and any("kanal verisi" in r for r in ranked[0].reasons)


def test_radar_markdown_shows_insufficient_family_data():
    from hat import radar
    md = radar.render_markdown({"tarih": "2027-01-19", "konular": [], "takvim": [], "depolar": {}, "degisen": [],
                                "cevrimici": False, "aile_performansi": {}})
    assert "Veri yetersiz" in md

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

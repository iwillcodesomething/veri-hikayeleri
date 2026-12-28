"""V22 yayın takvimi denetimi: çakışma, boş/eksik gün, konu serisi, uzun video aralığı."""
from __future__ import annotations

import datetime as dt
import json

from hat import takvim as T

UTC = dt.timezone.utc
START = dt.datetime(2026, 12, 23, 0, 0, tzinfo=UTC)   # 03:00 TR


def slot(day, hour_tr, kind="short", fam="energy", title=None):
    when = dt.datetime(2026, 12, day, hour_tr, 0, tzinfo=T.ISTANBUL).astimezone(UTC)
    return T.Slot(when, title or f"{fam} {day} {hour_tr}", kind, fam, "kanal")


def test_full_plan_has_no_problems():
    fams = ["energy", "health", "population"]
    slots = [slot(d, h, fam=fams[(d * 2 + (h > 12)) % 3]) for d in range(23, 30) for h in (2, 14)]
    slots.append(slot(24, 3, kind="long", fam="health"))
    slots = [s for s in slots if s.when >= START]
    res = T.check(slots, START, days=6)
    assert res["sorunlar"] == [] and res["gunler"][0]["short"] == 1  # 23.12 02:00 TR başlangıçtan önce


def test_conflict_empty_day_series_and_no_long():
    slots = [slot(24, 14), slot(24, 14, title="other"), slot(25, 2), slot(25, 14), slot(26, 2)]
    res = T.check(slots, START, days=8)
    text = " | ".join(res["sorunlar"])
    assert "Çakışma" in text and "art arda 5 Short" in text and "Short'suz gün" in text and "Uzun video yok" in text
    marks = {r["gun"]: r["isaret"] for r in res["gunler"]}
    assert marks["2026-12-23"] == "boş" and marks["2026-12-26"] == "eksik"
    assert "Çakışma" in T.render_markdown(res)


def test_unknown_family_does_not_form_series():
    slots = [slot(24, h, fam="bilinmeyen") for h in (1, 4, 7, 10, 13)]
    assert not any("seri" in p for p in T.check(slots, START, 2)["sorunlar"])


def test_sources_channel_and_queue():
    fam = {"Solar A #shorts": "energy"}
    vids = [{"snippet": {"title": "Solar A #shorts"}, "contentDetails": {"duration": "PT40S"},
             "status": {"privacyStatus": "private", "publishAt": "2026-12-25T11:00:00Z"}},
            {"snippet": {"title": "Public"}, "contentDetails": {"duration": "PT9M"}, "status": {"privacyStatus": "public"}},
            {"snippet": {"title": "Long one"}, "contentDetails": {"duration": "PT9M"},
             "status": {"privacyStatus": "private", "publishAt": "2026-12-24T00:00:00Z"}}]
    ch = T.from_channel(vids, fam)
    assert [(s.kind, s.family) for s in ch] == [("short", "energy"), ("long", "bilinmeyen")]
    q = {"ogeler": [{"durum": "bekliyor", "yayin_utc": "2026-12-27T11:00:00Z", "baslik": "Q", "tur": "short"},
                    {"durum": "tamam", "yayin_utc": "2026-12-27T11:00:00Z", "baslik": "D", "tur": "short"}]}
    assert [s.title for s in T.from_queue(q, fam)] == ["Q"]


def test_calistir_offline_with_queue(tmp_path, capsys):
    q = tmp_path / "kuyruk.json"
    q.write_text(json.dumps({"ogeler": [{"durum": "bekliyor", "yayin_utc": "2026-12-27T11:00:00Z", "baslik": "Q",
                                         "tur": "short"}]}))
    out = tmp_path / "takvim.md"
    assert T.calistir(5, q, offline=True, out=out, now=START) == 0
    assert "kuyruk" in out.read_text() and "1 zamanlanmış video" in out.read_text()


# ------------------------------------------------------------------ V23: yuva önerisi

def test_suggest_skips_taken_slots_and_respects_series():
    taken = [slot(24, 14, fam="health"), slot(25, 2, fam="health"), slot(25, 14, fam="health")]
    # 3 sağlık Short'u art arda: araya başka aile girmeden 4. sağlık Short'u hiçbir yuvaya konmaz
    assert T.suggest(taken, START, 3, "health") == []
    out2 = T.suggest(taken, START, 2, "energy")
    assert [t.astimezone(T.ISTANBUL).strftime("%d %H") for t in out2] == ["26 02", "26 14"]  # dolu yuvalar atlandı
    mixed = taken + [slot(26, 2, fam="energy")]
    assert [t.astimezone(T.ISTANBUL).strftime("%d %H") for t in T.suggest(mixed, START, 1, "health")] == ["26 14"]


def test_calistir_prints_suggestions(tmp_path):
    out = tmp_path / "t.md"
    T.calistir(5, None, offline=True, out=out, now=START, suggest_n=2, family="energy")
    md = out.read_text()
    assert "Önerilen yuvalar" in md and "2026-12-24T14:00 (TR)" in md and "2026-12-25T02:00 (TR)" in md


def test_third_daily_slot_starts_on_13_january():
    assert [T.yuvalar(dt.date(2027, 1, d)) for d in (12, 13)] == [(2, 14), (2, 14, 20)]
    start = dt.datetime(2027, 1, 10, 23, 30, tzinfo=UTC)      # 11.01 02:30 TR
    out = [t.astimezone(T.ISTANBUL).strftime("%d %H") for t in T.suggest([], start, 5, "bilinmeyen")]
    assert out == ["12 14", "13 02", "13 14", "13 20", "14 02"]
    iki = [T.Slot(dt.datetime(2027, 1, d, h, tzinfo=T.ISTANBUL).astimezone(UTC), f"{d} {h}", "short", "bilinmeyen", "kanal")
           for d in (12, 13) for h in (2, 14)]
    marks = {r["gun"]: r["isaret"] for r in T.check(iki, start, 3)["gunler"]}
    assert marks["2027-01-12"] == "" and marks["2027-01-13"] == "eksik" and marks["2027-01-11"] == "boş"

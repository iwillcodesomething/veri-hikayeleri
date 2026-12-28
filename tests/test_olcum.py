"""Günde iki kez ölçüm: son 7 gün, ilk 48 saat, tutan/tutmayan ayrımı (hat/yayin/olcum.py)."""
from __future__ import annotations

import datetime as dt
import json

import pytest

from hat.yayin import olcum
from tests.test_yayin import FakeGoogle, client

T = dt.datetime(2027, 1, 10, 7, 0, tzinfo=dt.timezone.utc)


def video(i, yayin, izlenme, baslik="Solar in Chile #shorts", tur="short"):
    return {"id": i, "baslik": baslik, "yayin_utc": olcum.yaz(yayin), "tur": tur, "sure_sn": 25, "izlenme": izlenme}


def okuma(t, videolar, gunluk=(), analytics=None):
    g = [{"gun": d, "izlenme": n} for d, n in gunluk]
    return {"okuma_utc": olcum.yaz(t), "kanal": {"abone": 3, "sayac": 0}, "videolar": videolar,
            "analytics": {"son_gun": g[-1]["gun"] if g else None, "gunluk": g, "videolar": analytics or {}}}


def saat(n):
    return dt.timedelta(hours=n)


def test_week_uses_counter_difference_when_a_reading_is_near():
    eski = okuma(T - saat(166), [video("a", T - saat(200), 100)])
    yeni = okuma(T, [video("a", T - saat(200), 130), video("b", T - saat(50), 400)])
    h = olcum.son_yedi_gun([eski, yeni])
    assert (h["yeni_izlenme"], h["fark"], h["yontem"], h["saat"]) == (430, -570, "sayac_farki", 166.0)


def test_week_falls_back_to_analytics_plus_counters():
    # 28.12.2026 09:59 TR okuması: 552 kesinleşen + 178 sayaçtan = 730
    t = dt.datetime(2026, 12, 28, 6, 59, tzinfo=dt.timezone.utc)
    gunler = [("2026-12-19", 298), ("2026-12-20", 177), ("2026-12-21", 351), ("2026-12-22", 13), ("2026-12-23", 118),
              ("2026-12-24", 56), ("2026-12-25", 14)]
    h = olcum.son_yedi_gun([okuma(t, [video("a", t - saat(190), 1205)], gunler)])
    assert h["yeni_izlenme"] == 730 and h["analytics_kesinlesen"] == 552 and h["sayacla_tamamlanan"] == 178
    assert h["baslangic_utc"] == "2026-12-21T08:00:00Z" and h["saat"] == 167.0


def test_week_is_unknown_without_any_basis():
    h = olcum.son_yedi_gun([okuma(T, [video("a", T - saat(20), 10)])])
    assert h["yeni_izlenme"] is None and h["yontem"] == "bilinmiyor"


@pytest.mark.parametrize("okumalar,beklenen", [
    ([(40, 80), (52, 86), (90, 95)], {"durum": "tamam", "alt": 80, "ust": 86, "izlenme": 83}),
    ([(20, 119)], {"durum": "suruyor", "saat": 20.0, "izlenme": 119}),
    ([(100, 95)], {"durum": "bilinmiyor", "en_cok": 95}),
    ([(100, 1)], {"durum": "tamam", "alt": 1, "ust": 1, "izlenme": 1}),
    ([(46, 46), (60, 42)], {"durum": "tamam", "alt": 42, "ust": 46, "izlenme": 44}),    # YouTube sayaçtan düşebilir
])
def test_first_48_hours(okumalar, beklenen):
    yayin = T - saat(200)
    seri = [okuma(yayin + saat(h), [video("a", yayin, n)]) for h, n in okumalar]
    assert olcum.ilk_48_saat(seri, seri[-1]["videolar"][0]) == beklenen


def test_winners_need_enough_shorts():
    def oz(sayilar):
        yayin = T - saat(60)
        v = [video(f"v{i}", yayin, n, b) for i, (n, b) in enumerate(sayilar)]
        return olcum.ozetle([okuma(yayin + saat(47), v), okuma(T, v)])
    az = oz([(100, "Solar"), (1, "Cities"), (50, "Solar"), (40, "Cities")])["kiyas"]
    assert az == {"yeterli": False, "olgun_short": 4, "en_az": 5}
    k = oz([(120, "Solar A"), (90, "Solar B"), (50, "Kids A"), (2, "Kids B"), (40, "Cities")])["kiyas"]
    assert k["ortanca"] == 50 and k["tutan"] == ["v0", "v1"] and k["tutmayan"] == ["v3"] == k["akisa_girmeyen"]
    assert k["konular"][0] == {"konu": "güneş", "short": 2, "ortanca": 105, "az_ornek": True}


@pytest.mark.parametrize("baslik,beklenen", [
    ("Netherlands or Australia: who gets more power from the sun? #shorts", "güneş"),
    ("In 2012, coal made 39% of Britain's power. Now it's 0.1% #shorts", "enerji"),
    ("Same island, 12 years apart: Haiti vs the Dominican Republic #shorts", "sağlık"),
    ("Botswana gained 21 years of life expectancy since 2000 #shorts", "sağlık"),
    ("Russia and Finland are neighbours. Their lives are 8.5 years apart #shorts", "sağlık"),
    ("Today's cities hold more people than the whole world in 1960 #Shorts", "şehirler"),
    ("South Korea is disappearing: 100 people, 13 grandchildren #shorts", "nüfus"),
    ("7 countries aren't even twice as rich as in 1800 #shorts", "para"),
])
def test_topic_from_title(baslik, beklenen):
    assert olcum.konu(baslik) == beklenen


def test_reading_writes_public_videos_only_and_no_secret(tmp_path):
    class Gizlili(FakeGoogle):
        def request(self, method, url, headers, body):
            r = super().request(method, url, headers, body)
            if "/youtube/v3/videos?" in url:
                d = r.json()
                d["items"].append({**d["items"][0], "id": "gizli1", "snippet": {"title": "Scheduled"},
                                   "status": {"privacyStatus": "private", "publishAt": "2027-02-01T00:00:00Z"}})
                return self._json(200, d)
            return r
    fake = Gizlili(existing={"Long one": "a1", "Short one": "b2"})
    o = olcum.calistir(client(fake), tmp_path, simdi=dt.datetime(2026, 12, 28, 7, 0, tzinfo=dt.timezone.utc))
    assert (tmp_path / "okumalar/2026-12-28/0700Z.json").exists()
    metin = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*") if p.is_file())
    assert "gizli" not in metin and "Scheduled" not in metin and "erisim" not in metin and "yenile" not in metin
    assert o["toplam_izlenme"] == 3400 and json.loads((tmp_path / "ozet.json").read_text())["okuma_tr"] == "28.12.2026 10:00"
    kisa = next(v for v in o["videolar"] if v["id"] == "b2")
    assert kisa["kalma_yuzde"] == 45 and kisa["etkin_izleme_yuzde"] == 35
    assert all(m == "GET" or u.startswith("https://oauth2") for m, u, *_ in fake.calls)      # yalnız okuma


def test_counters_survive_an_analytics_failure(tmp_path):
    o = olcum.calistir(client(FakeGoogle(existing={"Long one": "a1"}, analytics_enabled=False)), tmp_path)
    assert o["toplam_izlenme"] == 3400 and o["analytics_hata"] == "HTTP 403" and o["son_7_gun"]["yeni_izlenme"] is None
    assert "Analytics bu okumada alınamadı" in (tmp_path / "ozet.md").read_text(encoding="utf-8")

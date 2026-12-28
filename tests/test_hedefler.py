"""Hedef tablosu (28.12.2026): belge kaynaktan üretilir, hesap tutarlıdır, günü gelmeden karar sinyali çıkmaz."""
from __future__ import annotations

import copy
import datetime as dt

import pytest

from hat.yayin import hedefler as H
from hat.yayin import olcum
from tests.test_olcum import okuma, saat, video


def test_belge_kaynakla_ayni_ve_tablo_tutarli():
    t = H.yukle()
    assert H.BELGE.read_text(encoding="utf-8") == H.belge(t), "python -m hat hedefler çalıştır"
    h = t["hesap"]
    assert all(b["toplam"] - a["toplam"] == b["katki"] for a, b in zip(h, h[1:]))
    assert t["ana_hedef"]["deger"] == olcum.HEDEF == t["basamaklar"][-1]["hedef"] == 1000
    b = t["basamaklar"]
    assert [x["tarih"] for x in b] == sorted(x["tarih"] for x in b) and [x["hedef"] for x in b] == sorted(x["hedef"] for x in b)
    hepsi = b + t["adimlar"]
    assert len({x["id"] for x in hepsi}) == len(hepsi) and all(x["durum"] in H.DURUMLAR for x in hepsi)
    assert all(x[k] for x in t["adimlar"] for k in ("simdi", "katki", "hedef_metin", "yontem", "neden", "yedek"))


def _satir(tarih, **olcu):
    return {"basamaklar": [], "adimlar": [{"id": "X", "ad": "x", "hedef": 55, "sinir": 47, "hedef_metin": "≥ 55", "en_az": 2,
                                           "tarih": tarih, "durum": "bekliyor", "olcu": olcu}]}


T = dt.datetime(2027, 1, 11, 9, tzinfo=dt.timezone.utc)
YAYIN = T - saat(100)


@pytest.mark.parametrize("ilgilenilen,sinyal", [((60, 60), "tutuyor"), ((50, 50), "arasında"), ((40, 40), "tutmadı"),
                                                ((60, None), "elle değerlendir")])
def test_kalma_sinyali(ilgilenilen, sinyal):
    v = [video(f"v{i}", YAYIN, 100) for i in range(2)]
    a = {f"v{i}": {"izlenme": 100, "ort_izleme_yuzde": 80, "ilgilenilen": n} for i, n in enumerate(ilgilenilen)}
    k = [okuma(T, v, [("2027-01-08", 200)], a)]
    o = olcum.ozetle(k)
    sat = H.satirlar(_satir("2027-01-11", tur="kalma", baslangic="2027-01-01T00:00:00Z"), o, a)
    assert sinyal in sat[0]["sinyal"]
    erken = H.satirlar(_satir("2027-01-12", tur="kalma", baslangic="2027-01-01T00:00:00Z"), o, a)
    assert erken[0]["sinyal"] == "günü gelmedi"


def test_konu_giren_uzun_ve_ritim():
    v = [video("g", YAYIN, 90), video("s", YAYIN, 20, "Life expectancy #shorts"), video("e", YAYIN - saat(200), 1),
         video("u", YAYIN, 12, "Uzun", "long")]
    seri = [okuma(YAYIN + saat(47), v), okuma(T, v)]
    o = olcum.ozetle(seri)

    def d(hedef, **olcu):
        return H.deger({"hedef": hedef, "oran": 1.5, "olcu": olcu}, o, {})
    bas = "2027-01-05T00:00:00Z"
    assert d(75, tur="konu", konu="güneş", kiyas="sağlık", baslangic=bas)["tuttu"] is True
    assert d(95, tur="konu", konu="güneş", kiyas="sağlık", baslangic=bas)["tuttu"] is False
    assert d(75, tur="giren", baslangic=bas)["metin"] == "%100 (2/2 Short)"
    assert d(10, tur="uzun48", baslangic=bas)["deger"] == 12 and d(14, tur="cikan_short")["deger"] == 2
    assert d(5, tur="video", video_id="yok")["metin"] == "yayında değil"


def test_ozete_yazilir_ve_bozuk_tablo_olcumu_durdurmaz():
    k = [okuma(T, [video("a", YAYIN, 10)], [("2027-01-08", 10)])]
    o = olcum.hedef_ekle(olcum.ozetle(k), k)
    assert "## Hedefler" in olcum.markdown(o) and any(r["id"] == "B5" for r in o["hedefler"])
    bozuk = copy.deepcopy(H.yukle())
    del bozuk["adimlar"][0]["hedef"]
    o = olcum.hedef_ekle(olcum.ozetle(k), k, bozuk)
    assert o["hedefler"] == [] and "KeyError" in olcum.markdown(o)


def test_gunde_uc_short_karsilastirmasi():
    onceki = [video(f"o{i}", YAYIN - saat(48), 50) for i in range(4)] + [video("n", YAYIN - saat(48), 500, "8 billion people")]
    yeni = [video(f"y{i}", YAYIN, n) for i, n in enumerate((40, 20))] + [video("n2", YAYIN, 0, "More kids")]
    o = olcum.ozetle([okuma(YAYIN - saat(1), onceki), okuma(YAYIN + saat(47), onceki + yeni), okuma(T, onceki + yeni)])
    bas = olcum.yaz(YAYIN - saat(1))
    satir = {"hedef": 90, "en_az": 2, "olcu": {"tur": "tempo", "baslangic": bas, "ref_baslangic": olcum.yaz(YAYIN - saat(72)),
                                                "haric": ["nüfus"]}}
    d = H.deger(satir, o, {})
    assert d["deger"] == 60 and d["n"] == 2 and d["tuttu"] is False      # nüfus Short'ları iki tarafta da sayılmadı
    assert H.deger({**satir, "en_az": 3}, o, {})["tuttu"] is None

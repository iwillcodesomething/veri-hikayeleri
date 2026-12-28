"""27.12.2026 Short kuralları: tıklanamayan bağlantı kesin, diğerleri deneme (uyarı)."""
from __future__ import annotations

import datetime as dt

import pytest

from hat import ozgunluk, short_kurallari as K
from hat.quality import Gate
from hat.script import load_project

HAZIR = ["v3-born-elsewhere", "v2-fertility-1229", "v3-internet", "v2-phones-0101", "v2-solar-0101",
         "v3-work-hours", "v2-cities-0105", "v2-solar-0105", "v2-solar-0106"]
GUN = dt.date(2027, 1, 5)


def kapi(project, **kw):
    g = Gate()
    K.denetle(g, project, bugun=kw.pop("bugun", GUN), **kw)
    return g


@pytest.mark.parametrize("pid", HAZIR)
def test_hazir_paketler_butun_kurallara_uyuyor(pid):
    bad = [(c.name, c.detail) for c in kapi(load_project(pid)).checks if not c.ok]
    assert not bad, bad


@pytest.mark.parametrize("say", ["The full story is below.", "That story is linked below.", "Link in the description.",
                                 "The full story is in the description."])
def test_tiklanamayan_baglanti_sozu_uretimi_durdurur(say):
    p = load_project("v2-solar-0101")
    p.shorts[0].segments[-1].say = say
    g = kapi(p)
    assert not g.ok and any("tıklanamayan" in c.name and not c.ok and not c.warn_only for c in g.checks)


def test_ekrandaki_kart_da_denetlenir_ve_ilgili_video_acilinca_serbest():
    p = load_project("v2-solar-0101")
    p.shorts[0].segments[-1].visual["text"] = "Full story: link below"
    assert not kapi(p).ok
    assert kapi(p, a={**K.ayar(), "ilgili_video_acik": True}).ok


@pytest.mark.parametrize("say", ["Many people live below that line.", "Less than half fell below 2.1.",
                                 "Coal links the two countries."])
def test_siradan_below_kelimesi_takilmaz(say):
    assert not K.BAGLANTI_SOZU.search(say)


def test_deneme_kurallari_uyarir_ama_durdurmaz():
    p = load_project("v2-solar-0101")
    p.shorts[0].segments[-1].say = "And now a long closing line that keeps going well after the answer was given to everyone."
    g = kapi(p)
    assert g.ok and any("kapanış" in c.name and not c.ok for c in g.checks)
    p.shorts[0].segments[1].say += " word" * 40
    assert any("kelime (deneme)" in c.name and not c.ok for c in kapi(p).checks)


def test_uretilmis_projeler_yalniz_uyarir_ve_tarih_gecince_hatirlatir():
    p = load_project("v3-money-1800")
    assert kapi(p).ok and any(not c.ok for c in kapi(p).checks)
    son = dt.date.fromisoformat(str(K.ayar()["gozden_gecirme"]))
    ad = "Deneme kuralları gözden geçirildi"
    assert ad not in [c.name for c in kapi(p, bugun=son).checks]
    assert ad in [c.name for c in kapi(p, bugun=son + dt.timedelta(days=1)).checks]


def test_kapanis_karti_cekim_dizisinde_sayilmaz():
    fp = {"kind": "short", "shots": ["counter", "line", "endcard"]}
    assert ozgunluk._shots(fp) == ["counter", "line"] and fp["shots"][-1] == "endcard"
    assert ozgunluk._shots({"kind": "long", "shots": ["line", "endcard"]}) == ["line", "endcard"]


@pytest.mark.parametrize("hook,neden", [(None, "yok"), (["COAL VS SUN"], "soru işareti"), (["11.1% OR 9.8%?"], "rakam"),
                                        (["A", "B", "C?"], "2 satır"), (["W" * 40 + "?"], "harften uzun")])
def test_ilk_karede_soru_yoksa_uretim_durur(hook, neden):
    p = load_project("v2-solar-0101")
    p.raw["shorts"][0]["hook_line"] = hook
    g = kapi(p)
    assert not g.ok and any("hook_line" in c.name and not c.ok and neden in c.detail for c in g.checks)


def test_erken_cevap_uyarir_ama_durdurmaz():
    p = load_project("v2-solar-0101")
    p.shorts[0].segments[1].role = "payoff"
    g = kapi(p)
    assert g.ok and any("önce verilmiyor" in c.name and not c.ok for c in g.checks)


@pytest.mark.parametrize("renk,dolu", [("0x0D1117", False), ("yellow", True)])
def test_ilk_kare_olcumu_bos_kareyi_yakalar(tmp_path, renk, dolu):
    import subprocess

    from hat.render import FFMPEG
    v = tmp_path / "v.mp4"
    subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", f"color={renk}:s=270x480:d=0.2:r=30", str(v)], check=True)
    assert (K.ilk_kare_payi(v) >= K.ayar()["ilk_kare_en_az"]) == dolu

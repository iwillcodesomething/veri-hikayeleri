"""viral-ortak / mizah-duygu entegrasyonu. Gizli beceri deposu bu açık depoda yoktur; testler sahte bir puanla.py
ile çalışır, gerçek depo gerekmez."""
import json
import textwrap

import pytest

from hat import config, viral
from hat.script import load_project

SAHTE = textwrap.dedent('''
    import argparse, json
    p = argparse.ArgumentParser()
    for a in ("--platform", "--kategori", "--baslik", "--aciklama-dosyasi", "--etiketler"):
        p.add_argument(a, default="")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    n = len([t for t in a.etiketler.split(",") if t])
    print(json.dumps({"kontroller": [{"ozellik": "etiket_sayisi", "ad": "Etiket", "duzey": "A",
        "durum": "uygun" if n >= 16 else "geliştirilebilir", "oneri": "", "kanit": a.kategori}],
        "uyari": "sahte"}))
''')


@pytest.fixture
def sahte_beceri(tmp_path, monkeypatch):
    yol = tmp_path / "b" / "mizah-duygu" / "skill" / "viral-ortak" / "scripts"
    yol.mkdir(parents=True)
    (yol / "puanla.py").write_text(SAHTE, encoding="utf-8")
    monkeypatch.setenv("HAT_BECERILER", str(tmp_path / "b"))
    return yol


def test_gizli_beceriler_depoda_yok():
    skills = config.ROOT / ".claude" / "skills"
    assert (skills / "curvelore-metin" / "SKILL.md").is_file()
    assert not (skills / "viral-ortak").exists() and not (skills / "mizah-duygu").exists()
    assert ".beceriler/" in (config.ROOT / ".gitignore").read_text(encoding="utf-8")


def test_puanla_kategori_ve_etiket(sahte_beceri):
    s = viral.puanla("Why Japan Lives Longer", "x", [f"t{i}" for i in range(20)])
    assert s["kontroller"][0]["durum"] == "uygun" and s["kontroller"][0]["kanit"] == "Education"
    assert viral.puanla("x", "", [])["kontroller"][0]["durum"] == "geliştirilebilir"


def test_depo_yoksa_atlar(tmp_path, monkeypatch):
    monkeypatch.setenv("HAT_BECERILER", str(tmp_path / "yok"))
    monkeypatch.setattr(config, "BUILD_DIR", tmp_path / "build")
    assert viral.puanla("x") is None
    assert viral.calistir("v2-earth-peak") == 0
    metin = (tmp_path / "build" / "v2-earth-peak" / "viral-kontrol.md").read_text(encoding="utf-8")
    assert "atlandı" in metin and "Satış dili yok" in metin


def test_getir_erisim_yoksa_uretimi_durdurmaz(tmp_path, monkeypatch):
    monkeypatch.setenv("HAT_BECERILER", str(tmp_path / "b"))
    monkeypatch.setattr(viral, "DEPO", str(tmp_path / "olmayan-depo"))
    assert viral.getir() == 0


def test_satis_dili_isaretlenir():
    proje = load_project("v2-earth-peak")
    assert viral.satis_dili(proje) == []
    proje.long.segments[0].say = "You won't believe this number."
    assert any("You won't believe" in b for b in viral.satis_dili(proje))


def test_rapor_yazar(sahte_beceri, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BUILD_DIR", tmp_path / "build")
    assert viral.calistir("v2-earth-peak") == 0
    metin = (tmp_path / "build" / "v2-earth-peak" / "viral-kontrol.md").read_text(encoding="utf-8")
    assert "Uzun video" in metin and "Short başlıkları" in metin

"""28.12.2026 Short açılışı (FORMAT-V3 §11): soru yalnız `hook_line` olan Short'ta; değişiklik kaydı paketlerle uyumlu."""
from __future__ import annotations

import yaml

from hat import config
from hat.script import load_project
from hat.v2.render import hook_line


def test_soru_yalniz_short_ve_alan_varsa():
    p = load_project("v3-born-elsewhere")
    assert all(hook_line(p, s) for s in p.shorts) and hook_line(p, p.long) == []
    assert all(hook_line(load_project("v2-korea"), s) == [] for s in load_project("v2-korea").shorts)


def test_degisiklik_kaydi_her_projeyi_ve_harfi_taniyor():
    d = yaml.safe_load((config.DATA_DIR / "deney" / "short-degisiklikleri.yaml").read_text(encoding="utf-8"))
    for pid, k in d["projeler"].items():
        p = load_project(pid)
        assert set(k["degisiklik"]) <= set(d["degisiklikler"]) and all(hook_line(p, s) for s in p.shorts)
        assert ("C" in k["degisiklik"]) == all(s.segments[-1].role == "close" for s in p.shorts)
    assert not set(d["yedek"]) & set(d["projeler"])


def test_cevap_vurusundan_once_cevabi_soyleyen_sahne_yok():
    """AB Short'u soruyu 7. saniyede cevaplıyordu: "sun passed" cümlesi payoff'tan önce gelemez."""
    s = next(x for x in load_project("v2-solar-0101").shorts if x.id == "short-1-eu").segments
    ilk = next(i for i, x in enumerate(s) if x.role == "payoff")
    assert "passed coal" in s[ilk].say and not any("passed coal" in x.say for x in s[:ilk])

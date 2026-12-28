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

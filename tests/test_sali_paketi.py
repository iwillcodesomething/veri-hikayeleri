"""Salı 29.12.2026 paketi: iki proje render öncesi kapılardan geçiyor (rakam doğrulama, V19 rakam/kanca kuralı)."""
from __future__ import annotations

import pytest

from hat.factcheck import check_project
from hat.script import load_project
from hat.uzun_tutma import check_script

# 28.12: doğurganlık Short'ları 1 Ocak paketiyle yer değiştirdi (docs/SALI-PAKETI-2026-12-29.md)
PAKET = ["v3-born-elsewhere", "v2-solar-0101"]


@pytest.mark.parametrize("pid", PAKET)
def test_every_number_matches_data(pid):
    rep = check_project(load_project(pid))
    bad = [(r.id, r.note) for r in rep.results if not r.ok]
    assert not bad and not rep.uncovered, (bad, rep.uncovered)


@pytest.mark.parametrize("pid", PAKET)
def test_v19_title_number_and_rehook(pid):
    res = check_script(load_project(pid))
    assert res and all(r["ok"] for r in res), [r for r in res if not r["ok"]]


def test_package_is_one_long_and_six_shorts():
    projects = [load_project(p) for p in PAKET]
    assert sum(p.long is not None for p in projects) == 1
    assert sum(len(p.shorts) for p in projects) == 6

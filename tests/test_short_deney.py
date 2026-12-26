"""V14 Short tutma deneyi: karar kuralının her dalı ve veri yetersizliği (sayı uydurulmaz)."""
from __future__ import annotations

import json

from hat import olcum, short_deney as S

CFG = {"hedef_yuzde": 50, "yeni_baslangic": "2026-12-23", "olgunluk_gun": 3, "en_az_short": 5,
       "en_az_izlenme": 30, "karar_icin_en_cok": 15, "gruplar": {}}


def row(i, day, pct, views=200, tur="short"):
    return {"id": f"v{i}", "baslik": f"Short {i} #shorts", "yayin": day, "gizlilik": "public", "tur": tur,
            "sure_sn": 40, "views": views, "averageViewPercentage": pct}


def report(rows, end="2027-01-17"):
    return {"donem": ["2026-12-21", end], "videolar": rows}


OLD = [row(i, "2026-12-20", p) for i, p in enumerate([32, 28, 35, 30, 33, 29])]


def test_insufficient_data_says_so_and_invents_nothing():
    res = S.analyze(report(OLD + [row(90, "2026-12-24", 61), row(91, "2026-12-25", 58)]), CFG)
    assert res["karar"] == olcum.VERI_YETERSIZ and "2 olgun Short" in res["gerekce"]
    md = S.render_markdown(res)
    assert "VERİ YETERSİZ" in md and "veri yok" not in md.split("| Yeni |")[0]


def test_empty_report():
    res = S.analyze(report([]), CFG)
    assert res["karar"] == olcum.VERI_YETERSIZ and res["yeni"]["n"] == 0
    assert "| Yeni | veri yok |" in S.render_markdown(res)


def test_young_low_view_and_private_shorts_are_excluded():
    rows = OLD + [row(50 + i, "2026-12-27", 60) for i in range(5)]
    rows += [row(70, "2027-01-16", 90), row(71, "2026-12-28", 90, views=5)]
    rows.append({**row(72, "2026-12-28", 90), "gizlilik": "private"})
    rows.append(row(73, "2026-12-28", 90, tur="long"))
    res = S.analyze(report(rows), CFG)
    assert res["yeni"]["n"] == 5 and res["karar"] == "SÜRDÜR"
    assert any("3 günlük" in n for n in res["notlar"]) and any("30 izlenme" in n for n in res["notlar"])


def test_looping_screen_does_not_win_the_experiment():
    """%887'lik tek Short ortalamayı hedefin üstüne taşımaz: izleme yüzdesi %100'de kesilir."""
    new = [row(50 + i, "2026-12-27", p) for i, p in enumerate([887, 30, 31, 29, 32])]
    res = S.analyze(report(OLD + new), CFG)
    assert res["yeni"]["mean"] < 50 and res["karar"] != "SÜRDÜR"


def test_better_but_below_target():
    new = [row(50 + i, "2026-12-27", p) for i, p in enumerate([44, 46, 41, 45, 43])]
    res = S.analyze(report(OLD + new), CFG)
    assert res["karar"] == "SÜRDÜR VE İYİLEŞTİR"


def test_worse_means_go_back():
    new = [row(50 + i, "2026-12-27", p) for i, p in enumerate([20, 22, 19, 21, 18])]
    assert S.analyze(report(OLD + new), CFG)["karar"] == "GERİ DÖN"


def test_unclear_small_then_change_after_15():
    noisy = [31, 34, 29, 33, 30]
    assert S.analyze(report(OLD + [row(50 + i, "2026-12-27", p) for i, p in enumerate(noisy)]), CFG)["karar"] == "BEKLE"
    many = [row(50 + i, "2026-12-27", noisy[i % 5]) for i in range(15)]
    assert S.analyze(report(OLD + many), CFG)["karar"] == "DEĞİŞTİR"


def test_manual_group_override_and_config_file_loads():
    cfg = dict(CFG, gruplar={"v0": "disarida", "v1": "yeni"})
    res = S.analyze(report(OLD), cfg)
    assert res["eski"]["n"] == 4 and res["yeni"]["n"] == 1
    real = S.load_config()
    assert real["hedef_yuzde"] == 50 and str(real["yeni_baslangic"]) == "2026-12-23"


def test_cli_reads_latest_report_from_folder(tmp_path, capsys):
    from hat.cli import main
    (tmp_path / "2027-01-10.json").write_text(json.dumps(report(OLD, "2027-01-10")))
    (tmp_path / "2027-01-17.json").write_text(json.dumps(report(OLD + [row(50 + i, "2026-12-27", 55)
                                                                         for i in range(5)])))
    (tmp_path / "tutma.json").write_text("{}")
    assert main(["short-deney", "--rapor", str(tmp_path)]) == 0
    assert "SÜRDÜR" in capsys.readouterr().out and (tmp_path / "short-deney.md").is_file()
    assert main(["short-deney", "--rapor", str(tmp_path / "bos")]) == 3


def test_spearman():
    assert olcum.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert olcum.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == -1.0
    assert olcum.spearman([1, 2], [1, 2]) is None

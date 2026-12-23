"""V17 "vay be" kalibrasyonu: kayıt okuma, eşleştirme, korelasyon kararı, veri yetersizliği."""
from __future__ import annotations

import pytest

from hat import olcum, vay_kalibre as V


def score(i, crit):
    return {"baslik": f"S{i} #shorts", "olcutler": crit, "puan": len(crit)}


def row(i, views, pct=50, day="2026-12-24", tur="short"):
    return {"id": f"v{i}", "baslik": f"S{i} #shorts", "yayin": day, "gizlilik": "public", "tur": tur,
            "views": views, "averageViewPercentage": pct}


REP_END = "2027-01-17"   # yayından 24 gün sonra: günlük izlenme = izlenme / 24
CRIT = [["rakam"], ["rakam"], ["rakam", "ters"], ["rakam", "ters"], ["rakam", "ters", "buyukluk"],
        ["rakam", "ters", "buyukluk"], ["rakam", "ters", "buyukluk", "yakinlik"],
        ["rakam", "ters", "buyukluk", "yakinlik"], ["rakam", "ters", "buyukluk", "yakinlik", "kaynak"]]


def rep(rows):
    return {"donem": ["2026-12-21", REP_END], "videolar": rows}


def test_empty_registry_file_is_insufficient(tmp_path):
    f = tmp_path / "vay.yaml"
    f.write_text("puanlar: []\n", encoding="utf-8")
    scores = V.load_scores(f)
    assert scores == []
    res = V.analyze(rep([row(1, 100)]), scores)
    assert res["gruplar"]["short"]["karar"] == olcum.VERI_YETERSIZ
    assert "en az 8" in V.render_markdown(res)


def test_unknown_criterion_rejected(tmp_path):
    f = tmp_path / "p.yaml"
    f.write_text("puanlar:\n  - baslik: x\n    olcutler: [rakam, sasirtici]\n")
    with pytest.raises(ValueError):
        V.load_scores(f)


def test_score_predicts_views_and_threshold():
    views = [100, 120, 150, 140, 600, 650, 900, 1000, 1200]
    scores = [score(i, c) for i, c in enumerate(CRIT)]
    res = V.analyze(rep([row(i, v) for i, v in enumerate(views)]), scores)
    g = res["gruplar"]["short"]
    assert g["karar"] == "PUAN İŞE YARIYOR" and g["rho_izlenme"] > 0.9 and g["esik"] == 3
    assert g["olcutler"]["buyukluk"]["ortanca_var"] > g["olcutler"]["buyukluk"]["ortanca_yok"]
    assert res["gruplar"]["long"]["karar"] == olcum.VERI_YETERSIZ


def test_score_does_not_predict():
    views = [900, 100, 700, 300, 120, 800, 200, 150, 500]
    res = V.analyze(rep([row(i, v) for i, v in enumerate(views)]), [score(i, c) for i, c in enumerate(CRIT)])
    assert res["gruplar"]["short"]["karar"] in ("PUAN TAHMİN ETMİYOR", "ZAYIF İLİŞKİ")


def test_young_private_and_unpublished_are_skipped():
    rows = [row(0, 100, day="2027-01-16"), {**row(1, 100), "gizlilik": "private"}]
    res = V.analyze(rep(rows), [score(0, ["rakam"]), score(1, ["rakam"]), score(2, ["rakam"])])
    assert res["gruplar"]["short"]["n"] == 0 and "1 puanlı başlık raporda yok" in res["notlar"][0]


def test_cli(tmp_path, capsys):
    import json
    from hat.cli import main
    (tmp_path / "2027-01-17.json").write_text(json.dumps(rep([row(1, 10)])))
    assert main(["vay-kalibre", "--rapor", str(tmp_path)]) == 0
    assert "VERİ YETERSİZ" in capsys.readouterr().out


def test_real_registry_is_valid():
    """data/vay-puanlari.yaml: geçerli ölçütler, tekrarsız başlıklar, Short'larda üretim eşiği (≥ 4)."""
    scores = V.load_scores()
    titles = [r["baslik"] for r in scores]
    assert len(titles) == len(set(titles))
    for r in scores:
        assert 0 <= r["puan"] <= 5 and r.get("tarih") and r.get("proje") and r.get("parca")
        if "#shorts" in r["baslik"]:
            assert r["puan"] >= 4, r["baslik"]

"""V16 dil getirisi: ülke vekili, karar kuralı, dublaj raporlarının git dallarından okunması."""
from __future__ import annotations

import json
import subprocess

from hat import dil_getirisi as D, olcum
from hat.yayin import rapor


def vid(i, langs, countries, day="2026-12-01"):
    return {"id": f"v{i}", "baslik": f"V{i}", "yayin": day, "tur": "short", "diller": langs, "ulkeler": countries}


def test_insufficient_total_views():
    res = D.analyze({"donem": ["2026-12-21", "2027-01-17"], "videolar": [vid(1, ["es"], {"US": 300, "MX": 40})]})
    assert res["toplam_izlenme"] == 340
    assert all(d["karar"] == olcum.VERI_YETERSIZ for d in res["diller"].values())
    assert "1000" in res["not"] and olcum.VERI_YETERSIZ in D.render_markdown(res)


def test_shares_and_decisions():
    vids = [vid(1, ["es", "pt", "de", "ja"], {"US": 900, "MX": 40, "ES": 10, "BR": 15, "DE": 2}),
            vid(2, ["es", "pt", "de", "ja"], {"US": 1000, "AR": 10, "PT": 5}),
            vid(3, ["tr"], {"US": 200, "TR": 1}, day="2027-01-10"),
            vid(4, [], {"IN": 500})]
    res = D.analyze({"donem": ["2026-12-21", "2027-01-17"], "videolar": vids})
    d = res["diller"]
    assert d["es"]["izlenme"] == 60 and abs(d["es"]["pay_yuzde"] - 100 * 60 / 1982) < 0.01
    assert d["es"]["karar"] == "TUT, DUBLAJ ÖNCELİKLİ"          # %3,0
    assert d["pt"]["karar"] == "TUT (altyazı yeter)"            # %1,0
    assert d["de"]["karar"] == "DUBLAJI BIRAK"                  # %0,1, 47 günlük
    assert d["tr"]["karar"] == "İZLE"                           # %0,5 ama 7 günlük
    assert d["hi"]["karar"] == olcum.VERI_YETERSIZ and d["hi"]["video"] == 0  # yerel başlığı olan video yok
    assert "vekil" in D.render_markdown(res)


def test_dub_branch_names():
    m = D.DUB_BRANCH.match("origin/dublaj-cikti/v3-health-spending-shorts-b-ar")
    assert (m["proje"], m["deneme"], m["dil"]) == ("v3-health-spending-shorts", "b", "ar")
    m = D.DUB_BRANCH.match("origin/dublaj-cikti/korea-tr")
    assert (m["proje"], m["deneme"], m["dil"]) == ("korea", None, "tr")


def test_dub_reports_from_real_git_and_cost(tmp_path):
    bare, work = tmp_path / "o.git", tmp_path / "w"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    g = ["git", "-C", str(work), "-c", "user.name=t", "-c", "user.email=t@t"]
    for branch, lang, ok, budget in (("korea-tr", "tr", False, [{"bolum": "b06"}]), ("korea-b-tr", "tr", True, []),
                                     ("korea-es", "es", True, [])):
        subprocess.run(g + ["checkout", "-q", "--orphan", branch], check=True)
        (work / f"dublaj-raporu-{lang}.json").write_text(json.dumps(
            [{"key": "short-1-korea", "lang": lang, "ok": ok, "max_speed": 1.3 if not ok else 1.1, "budget": budget,
              "cer": 0.05}]))
        subprocess.run(g + ["add", "-A"], check=True)
        subprocess.run(g + ["commit", "-qm", branch], check=True)
        subprocess.run(g + ["push", "-q", str(bare), f"HEAD:refs/heads/dublaj-cikti/{branch}"], check=True)
        subprocess.run(g + ["rm", "-q", "-r", "--cached", "."], check=True)
        for f in work.glob("dublaj-raporu-*.json"):
            f.unlink()
    clone = tmp_path / "c"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], check=True)
    subprocess.run(["git", "-C", str(clone), "fetch", "-q", "origin",
                    "+refs/heads/dublaj-cikti/*:refs/remotes/origin/dublaj-cikti/*"], check=True)
    reps = D.dub_reports_from_git(clone)
    assert sorted((r["dil"], r["deneme"]) for r in reps) == [("es", "a"), ("tr", "a"), ("tr", "b")]
    cost = D.dub_cost(reps)
    assert cost["tr"] == {"is": 2, "basarisiz": 1, "yeniden_deneme": 1, "kisaltma_bolum": 1, "en_yuksek_hiz": 1.3,
                          "cer": 0.05, "motor": "Chatterbox"}
    assert cost["de"] == {"is": 0}


def test_collect_reads_localizations_and_countries(monkeypatch):
    vids = [{"id": "a1", "snippet": {"title": "A", "publishedAt": "2026-12-20T00:00:00Z"},
             "contentDetails": {"duration": "PT40S"}}]
    monkeypatch.setattr(rapor, "channel_videos", lambda c: ({}, vids))
    monkeypatch.setattr(rapor, "query", lambda c, s, e, m, dimensions=None, filters=None, **k:
                        [{"country": "US", "views": 10}, {"country": "MX", "views": 3}])

    class C:
        def get(self, url, params, where=""):
            assert params["part"] == "localizations"
            return {"items": [{"id": "a1", "localizations": {"es": {}, "tr": {}}}]}
    data = D.collect(C(), days=28)
    v = data["videolar"][0]
    assert v["diller"] == ["es", "tr"] and v["ulkeler"] == {"US": 10, "MX": 3} and v["tur"] == "short"


def test_cli_without_data_and_with_file(tmp_path, capsys):
    from hat.cli import main
    assert main(["dil-getirisi", "--veri", str(tmp_path / "yok.json")]) == 3
    f = tmp_path / "dil-verisi.json"
    f.write_text(json.dumps({"donem": ["2026-12-21", "2027-01-17"], "videolar": [vid(1, ["es"], {"MX": 5})]}))
    assert main(["dil-getirisi", "--veri", str(f), "--cikti", str(tmp_path)]) == 0
    assert (tmp_path / "dil-getirisi.md").is_file()

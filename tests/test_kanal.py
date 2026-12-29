"""İki kanal, tek proje: token seçimi, yüklemeden önce kanal kimliği denetimi, ortak kota defteri."""
from __future__ import annotations

import pytest

from hat.yayin import google, kanal, paket, yukle, kuyruk as K
from hat.yayin.google import Client, Credentials
from test_kuyruk import Clock, QuotaGoogle, T0, _queue, _runner  # noqa: F401
from test_yayin import FakeGoogle, client, pkg  # noqa: F401

ENV = {"YT_CLIENT_ID": "id", "YT_CLIENT_SECRET": "s", "YT_REFRESH_TOKEN": "ana-tok"}


def test_credentials_pick_channel_token():
    assert Credentials.from_env(ENV).refresh_token == "ana-tok"
    assert Credentials.from_env(dict(ENV, YT_REFRESH_TOKEN_GLOBAL="g-tok"), kanal="global").refresh_token == "g-tok"
    assert Credentials.from_env(dict(ENV, YT_KANAL="global", YT_REFRESH_TOKEN_GLOBAL="g")).kanal == "global"
    with pytest.raises(google.MissingCredentials):
        Credentials.from_env(ENV, kanal="global")  # global sır yok
    with pytest.raises(google.MissingCredentials):
        Credentials.from_env(ENV, kanal="baska")


def test_verify_channel_id():
    fake = FakeGoogle()
    assert kanal.dogrula(client(fake), "ana") == "UCtest"
    with pytest.raises(kanal.KanalHatasi):
        kanal.dogrula(client(fake), "global")  # token ana kanalın, global UCglobal beklenir


def test_expected_id_from_sample_video_or_refuse(tmp_path):
    class C:
        creds = Credentials("i", "s", "t")

        def get(self, url, params, where=""):
            if url.endswith("/channels"):
                return {"items": [{"id": "UCa"}]}
            return {"items": [{"snippet": {"channelId": "UCa"}}]}

    f = tmp_path / "k.json"
    f.write_text('{"ana": {"kimlik": null, "ornek_video": "V1"}, "global": {"kimlik": null, "ornek_video": null}}')
    assert kanal.dogrula(C(), "ana", f) == "UCa"
    with pytest.raises(kanal.KanalHatasi):
        kanal.dogrula(C(), "global", f)  # kimlik de örnek video da yok: yükleme yok


def test_publish_refuses_package_for_other_channel(pkg):
    (pkg / "paket-ayar.json").write_text('{"kanal": "global"}')
    fake = FakeGoogle()
    with pytest.raises(kanal.KanalHatasi):
        yukle.publish(client(fake), paket.schedule(paket.discover(pkg, use_probe=False), None, privacy="private"),
                      pkg / "yayin-sonucu.json", log=lambda *a: None)
    assert not fake.uploads


def test_queue_wrong_token_for_global_skips_it_and_keeps_shared_ledger(pkg, tmp_path):
    q = _queue(pkg, tmp_path, only={"short-1-peak"})
    g = dict(q["ogeler"][0], kimlik="paket/test#short-1-peak#g", kanal="global")
    q["ogeler"].append(g)  # aynı paket öğesi global kanala yazılmış: paket kanalı tutmaz, atlanır
    fake = QuotaGoogle()
    s = _runner(fake, q, pkg, Clock(T0), tmp_path / "kuyruk.json",
                client_for=lambda k: client(FakeGoogle())).run()
    assert s["islenen"] == ["short-1-peak"] and s["atlanan"] == ["short-1-peak"]
    assert len(fake.uploads) == 1 and q["harcama"]
    assert any("kanal denetimi" in n for n in q["ogeler"][1]["notlar"])


def test_queue_global_channel_mismatch_uploads_nothing(pkg, tmp_path):
    (pkg / "paket-ayar.json").write_text('{"kanal": "global"}')
    q = _queue(pkg, tmp_path, only={"short-1-peak"})
    assert q["ogeler"][0]["kanal"] == "global"
    wrong = FakeGoogle()  # token UCtest kanalının; global için UCglobal beklenir
    s = _runner(None, q, pkg, Clock(T0), tmp_path / "kuyruk.json", client_for=lambda k: client(wrong)).run()
    assert s["atlanan"] == ["short-1-peak"] and not wrong.uploads
    right = FakeGoogle()
    right.channel_id = "UCglobal"
    q["ogeler"][0]["notlar"] = []
    s = _runner(None, q, pkg, Clock(T0), tmp_path / "kuyruk.json", client_for=lambda k: client(right)).run()
    assert s["islenen"] == ["short-1-peak"] and len(right.uploads) == 1


def test_cli_dry_run_uses_package_channel(pkg, monkeypatch, capsys):
    """Global paket: deneme global kanal istemcisiyle erişim ve kanal kimliği denetler."""
    from hat.yayin import cli as ycli
    from test_yayin import _cli
    (pkg / "paket-ayar.json").write_text('{"kanal": "global", "kategori": "komedi"}')
    asked = []
    g = FakeGoogle()
    g.channel_id = "UCglobal"
    monkeypatch.setattr(ycli, "_client", lambda kanal=None: asked.append(kanal) or client(g))
    for k, v in {"YT_CLIENT_ID": "i", "YT_CLIENT_SECRET": "s", "YT_REFRESH_TOKEN_GLOBAL": "g"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("YT_REFRESH_TOKEN", raising=False)
    _cli(["yayinla", str(pkg)])
    out = capsys.readouterr().out
    assert asked == ["global"] and "Kanal kimliği denetimi: global = UCglobal" in out and '"categoryId": "23"' in out

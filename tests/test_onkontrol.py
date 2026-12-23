"""V13 ön kontrol testleri. 22 Aralık sabahki "GitHub oturumu geçersiz" durumu git'in gerçek hata metinleriyle."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from hat import config, onkontrol as O

REMOTE = "https://github.com/iwillcodesomething/veri-hikayeleri"

# git'in ve GitHub'ın bu durumlarda verdiği metinler
AUTH_ERRORS = [
    "remote: Invalid username or password.\nfatal: Authentication failed for "
    "'https://github.com/iwillcodesomething/veri-hikayeleri/'",
    "fatal: could not read Username for 'https://github.com': terminal prompts disabled",
    "fatal: unable to access 'https://github.com/iwillcodesomething/veri-hikayeleri/': "
    "The requested URL returned error: 403",
    "fatal: unable to access 'https://github.com/iwillcodesomething/veri-hikayeleri/': "
    "The requested URL returned error: 401",
    "remote: Permission to iwillcodesomething/veri-hikayeleri.git denied to bot.",
]


def fake_run(table):
    """table: komutun ilk 3 sözcüğü → (kod, stdout, stderr)."""
    def run(cmd, cwd=None, timeout=40):
        for key, val in table.items():
            if " ".join(cmd).startswith(key):
                return val
        return 0, "", ""
    return run


@pytest.mark.parametrize("err", AUTH_ERRORS)
def test_invalid_github_session_is_caught(err):
    assert O.classify_git_error(err) == "oturum"
    res = O.yukleme("paket/2026-12-20-earth-ek-shortlar", None, REMOTE,
                    run=fake_run({"git ls-remote": (128, "", err)}), free_gb=lambda p: 50)
    assert res.errors and res.errors[0].startswith("GitHub oturumu geçersiz")
    assert "Ön kontrol GEÇMEDİ" in res.markdown()


def test_22_december_morning_scenario_stops_production_before_work():
    """Zamanlanmış çalışmada oturum düşük: üretim ön kontrolü ilk satırda durur (render başlamadan)."""
    run = fake_run({"git ls-remote": (128, "", AUTH_ERRORS[1]), "git rev-parse --abbrev-ref": (0, "main\n", "")})
    res = O.uretim(Path("."), REMOTE, run=run, free_gb=lambda p: 50, which=lambda n: "/usr/bin/" + n,
                   find=lambda n: object())
    assert any("GitHub oturumu geçersiz" in e for e in res.errors)


def test_other_git_failures_are_named_differently():
    assert O.classify_git_error("remote: Repository not found.\nfatal: repository 'x' not found") == "bulunamadi"
    assert O.classify_git_error("fatal: unable to access 'x': Could not resolve host: github.com") == "ag"
    res = O.Result()
    O.check_github(res, REMOTE, run=fake_run({"git ls-remote": (128, "", "remote: Repository not found.")}))
    assert "görünmüyor" in res.errors[0]


def test_missing_branch_and_bad_branch_name():
    run = fake_run({"git ls-remote": (0, "", "")})
    res = O.yukleme("paket/yok", None, REMOTE, run=run, free_gb=lambda p: 50)
    assert "Paket dalı yok" in res.errors[0]
    assert "Geçersiz" in O.yukleme("main; rm -rf /", None, REMOTE, run=run).errors[0]


def test_real_git_against_local_bare_repo(tmp_path):
    """Gerçek git süreci: dal var/yok ve olmayan depo (kimlik istemi kapalı, takılmaz)."""
    bare = tmp_path / "depo.git"
    work = tmp_path / "is"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    (work / "a.txt").write_text("x")
    g = ["git", "-C", str(work), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g + ["add", "."], check=True)
    subprocess.run(g + ["commit", "-qm", "x"], check=True)
    subprocess.run(g + ["push", "-q", str(bare), "HEAD:refs/heads/paket/deneme"], check=True)
    res = O.yukleme("paket/deneme", None, str(bare), free_gb=lambda p: 50)
    assert not res.errors and "paket/deneme" in res.ok[0]
    assert "Paket dalı yok" in O.yukleme("paket/baska", None, str(bare), free_gb=lambda p: 50).errors[0]
    res = O.yukleme("paket/deneme", None, str(tmp_path / "yok.git"), free_gb=lambda p: 50)
    assert res.errors and "görünmüyor" in res.errors[0]


def test_model_disk_tools_modules(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KOKORO_MODEL", tmp_path / "m.onnx")
    monkeypatch.setattr(config, "KOKORO_VOICES", tmp_path / "v.bin")
    res = O.Result()
    O.check_model(res)
    assert "python -m hat model" in res.errors[0]
    (tmp_path / "m.onnx").write_bytes(b"0" * 2_000_000)
    (tmp_path / "v.bin").write_bytes(b"0" * 2_000_000)
    res = O.Result()
    O.check_model(res)
    assert not res.errors
    res = O.Result()
    O.check_disk(res, tmp_path, 6.0, free_gb=lambda p: 2.5)
    assert "Disk dolu" in res.errors[0]
    O.check_disk(res, tmp_path, 6.0, free_gb=lambda p: 7.0)
    assert "sınırda" in res.warnings[0]
    O.check_tools(res, which=lambda n: None if n == "ffprobe" else "/x")
    assert "ffprobe" in res.errors[-1]
    O.check_modules(res, names=("numpy", "olmayan_paket_xyz"))
    assert "olmayan_paket_xyz" in res.errors[-1] and "numpy" not in res.errors[-1]


def test_upload_disk_scales_with_package_and_secrets_not_printed(tmp_path):
    (tmp_path / "v.mp4").write_bytes(b"0" * 1000)
    run = fake_run({"git ls-remote": (0, "abc\trefs/heads/paket/x\n", "")})
    res = O.yukleme("paket/x", tmp_path, REMOTE, local_upload=True, run=run, free_gb=lambda p: 50,
                    which=lambda n: "/x", env={"YT_CLIENT_ID": "gizli-deger"})
    assert any("YT_REFRESH_TOKEN" in e for e in res.errors)
    assert "gizli-deger" not in res.markdown()


def test_branch_warnings():
    run = fake_run({"git rev-parse --abbrev-ref": (0, "ozellik/x\n", ""), "git rev-parse main": (0, "aaa\n", ""),
                    "git ls-remote": (0, "bbb\trefs/heads/main\n", ""), "git merge-base": (1, "", "")})
    res = O.Result()
    O.check_branch(res, Path("."), REMOTE, run=run)
    assert any("uretim/*" in w for w in res.warnings) and any("geride" in w for w in res.warnings)
    res = O.Result()
    O.check_branch(res, Path("."), REMOTE, run=fake_run({"git rev-parse --abbrev-ref": (128, "", "not a git")}))
    assert "klonlanmamış" in res.errors[0]


def test_cli_exit_codes(monkeypatch, capsys):
    from hat.cli import main
    monkeypatch.setattr(O, "_run", fake_run({"git remote get-url": (0, REMOTE + "\n", ""),
                                             "git ls-remote": (128, "", AUTH_ERRORS[0])}))
    assert main(["onkontrol", "yukleme", "--dal", "paket/x"]) == 1
    assert "GitHub oturumu geçersiz" in capsys.readouterr().out

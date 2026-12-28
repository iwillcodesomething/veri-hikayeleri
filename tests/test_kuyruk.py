"""V12 kuyruk testleri: kota dolunca iş ertesi güne kayar, çift yükleme olmaz. Google'a bağlanılmaz."""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
from pathlib import Path

import pytest
import yaml

from hat.yayin import google, kuyruk as K
from test_yayin import FakeGoogle, client, pkg, SRT, _cli  # noqa: F401  (pkg fikstürü)

ROOT = Path(__file__).resolve().parent.parent
UTC = dt.timezone.utc
LANGS10 = ["ar", "de", "es", "fr", "hi", "id", "ja", "pt", "ru", "tr"]


class QuotaGoogle(FakeGoogle):
    """Gerçek birim maliyetleriyle günlük kota sayan sahte Google."""

    def __init__(self, limit=10_000, **kw):
        super().__init__(**kw)
        self.limit, self.used = limit, 0

    def reset(self):
        self.used = 0

    def _cost(self, method, url):
        path = urllib.parse.urlparse(url).path
        if path.endswith("/upload/youtube/v3/videos") and method == "POST":
            return 0  # ayrı yükleme kovası (günde 100 çağrı); ortak kotadan düşmez
        if path.endswith("/upload/youtube/v3/captions"):
            return 400
        if path.endswith("/thumbnails/set"):
            return 50
        if url.startswith("https://upload.example/") or url == google.TOKEN_URL:
            return 0
        return 1

    def request(self, method, url, headers, body):
        cost = self._cost(method, url)
        if cost and self.used + cost > self.limit:
            self.calls.append((method, url, dict(headers), body))
            return self._json(403, {"error": {"errors": [{"reason": "quotaExceeded"}], "message": "quota"}})
        self.used += cost
        return super().request(method, url, headers, body)


@pytest.fixture
def big_pkg(pkg):
    """Uzun videoya 10 dil, Short'lara es+pt altyazısı (gerçek paketlerdeki gibi)."""
    for lg in LANGS10:
        (pkg / f"uzun-video-altyazi.{lg}.srt").write_text(SRT)
        for s in ("short-1-peak", "short-2-billions"):
            (pkg / f"{s}-altyazi.{lg}.srt").write_text(SRT)
    return pkg


T0 = dt.datetime(2026, 12, 22, 18, 0, tzinfo=UTC)  # 21:00 TR, salı akşamı


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def _runner(fake, q, pkg, clock, path, real=True, **kw):
    return K.Runner(client(fake) if fake else None, q, {"paket/test": pkg}, lambda: K.save(path, q),
                    real=real, now=clock, log=lambda *a: None, thumb_wait_min=0, **kw)


def _queue(pkg, tmp_path, start="2026-12-24T03:00", **kw):
    q = K.load(tmp_path / "kuyruk.json")
    K.add(q, pkg, "paket/test", "Ekrem 22.12 'yayınla'", K.parse_start(start), "v3", now=T0, **kw)
    return q


# ------------------------------------------------------------------ zaman ve plan

def test_reset_is_pacific_midnight():
    assert K.quota_day(T0) == "2026-12-22"
    assert K.next_reset(T0) == dt.datetime(2026, 12, 23, 8, 10, tzinfo=UTC)  # 11:10 TR (PST)
    summer = dt.datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
    assert K.next_reset(summer) == dt.datetime(2026, 7, 2, 7, 10, tzinfo=UTC)  # PDT


def test_add_costs_and_plan_split_over_days(big_pkg, tmp_path):
    q = _queue(big_pkg, tmp_path)
    costs = {e["anahtar"]: K.entry_cost(e) for e in q["ogeler"]}
    assert costs == {"uzun-video": 1 + 11 * 400 + 50, "short-1-peak": 1 + 3 * 400 + 50,
                     "short-2-billions": 1251}
    rows = K.plan(q, T0, budget=6000)
    assert [r.entry["anahtar"] for r in rows] == ["uzun-video", "short-1-peak", "short-2-billions"]
    assert [r.day for r in rows] == ["2026-12-22", "2026-12-22", "2026-12-23"]
    assert not any(r.late for r in rows)
    text = K.describe(q, T0, 6000)
    assert "short-2-billions" in text and "~1251 birim" in text
    # 9.000 bütçeyle (video yükleme ayrı kovada) üçü de aynı gün sığar
    assert {r.day for r in K.plan(q, T0, budget=9000)} == {"2026-12-22"}


def test_add_rejects_bad_branch_and_public_now(pkg, tmp_path):
    q = K.load(tmp_path / "k.json")
    with pytest.raises(ValueError):
        K.add(q, pkg, "main; rm -rf /", "onay", None, privacy="private")
    with pytest.raises(ValueError):
        K.add(q, pkg, "paket/x", "onay", None, privacy=None)
    added = K.add(q, pkg, "paket/x", "onay", K.parse_start("2026-12-24T03:00"), now=T0)
    assert len(added) == 3
    assert K.add(q, pkg, "paket/x", "onay", K.parse_start("2026-12-24T03:00"), now=T0) == []  # iki kez girmez


# ------------------------------------------------------------------ kabul ölçütü: kota → ertesi gün, çift yükleme yok

def test_quota_exceeded_moves_rest_to_next_day_without_duplicates(big_pkg, tmp_path, monkeypatch):
    from hat.yayin import yukle
    monkeypatch.setattr(yukle, "CHUNK", 1024)
    path = tmp_path / "kuyruk.json"
    q = _queue(big_pkg, tmp_path)
    fake = QuotaGoogle(limit=4800)  # başka araçlar kotanın bir kısmını harcamış gibi
    clock = Clock(T0)
    s = _runner(fake, q, big_pkg, clock, path).run()
    assert s["islenen"] == ["uzun-video"] and s["durdu"] == "quotaExceeded"
    assert s["ertelenen"] == ["short-1-peak", "short-2-billions"]
    by = {e["anahtar"]: e for e in K.load(path)["ogeler"]}
    # video ayrı kovadan yüklendi, ilk altyazıda ortak kota bitti: adımlar ertesi güne
    assert by["uzun-video"]["durum"] == K.DONE and by["short-1-peak"]["durum"] == K.UPLOADED
    assert by["short-1-peak"]["eksik"] == ["altyazi:en", "altyazi:es", "altyazi:pt", "kucuk_resim"]
    assert by["short-1-peak"]["sonraki_deneme_utc"] == "2026-12-23T08:10:00Z"
    assert len(fake.uploads) == 2

    # aynı gün yeniden çalıştırma: hiçbir istek gitmez
    n = len(fake.calls)
    q2 = K.load(path)
    s = _runner(fake, q2, big_pkg, Clock(T0 + dt.timedelta(hours=3)), path).run()
    assert len(fake.calls) == n and not s["islenen"]

    # kota sıfırlandıktan sonra kalanlar yüklenir; Short'larda uzun videonun bağlantısı var
    fake.reset()
    q3 = K.load(path)
    s = _runner(fake, q3, big_pkg, Clock(dt.datetime(2026, 12, 23, 8, 20, tzinfo=UTC)), path).run()
    assert s["islenen"] == ["short-1-peak", "short-2-billions"]
    assert len(fake.uploads) == 3  # short-1 ikinci kez yüklenmedi
    long_id = by["uzun-video"]["video_id"]
    short = fake.videos[K.load(path)["ogeler"][1]["video_id"]]
    assert f"https://youtu.be/{long_id}" in short["body"]["snippet"]["description"]
    assert short["body"]["status"]["publishAt"] == "2026-12-25T00:00:00Z"  # 25.12 03:00 TR, kaymadı

    # paket sonucu yayın aracıyla ortak: `hat yayinla` aynı paketi yeniden yüklemez
    res = json.loads((big_pkg / "yayin-sonucu.json").read_text())["videolar"]
    assert set(res) == {"uzun-video", "short-1-peak", "short-2-billions"}
    from hat.yayin import paket
    items = paket.discover(big_pkg, use_probe=False)
    yukle.publish(client(fake), paket.schedule(items, None, privacy="private"),
                  big_pkg / "yayin-sonucu.json", log=lambda *a: None)
    assert len(fake.uploads) == 3

    # üçüncü gün: kuyruk boş, hiçbir şey yüklenmez
    s = _runner(fake, K.load(path), big_pkg, Clock(dt.datetime(2026, 12, 24, 9, 0, tzinfo=UTC)), path).run()
    assert not s["islenen"] and len(fake.uploads) == 3


def test_quota_during_captions_resumes_only_missing_steps(big_pkg, tmp_path, monkeypatch):
    from hat.yayin import yukle
    monkeypatch.setattr(yukle, "CHUNK", 1024)
    path = tmp_path / "kuyruk.json"
    q = _queue(big_pkg, tmp_path, only={"short-1-peak"})
    fake = QuotaGoogle(limit=300)  # okuma + video (ayrı kova) sığar, ilk altyazıda kota biter
    s = _runner(fake, q, big_pkg, Clock(T0), path).run()
    e = K.load(path)["ogeler"][0]
    assert s["durdu"] == "quotaExceeded" and e["durum"] == K.UPLOADED and e["video_id"]
    assert e["eksik"] == ["altyazi:en", "altyazi:es", "altyazi:pt", "kucuk_resim"]
    fake.reset()
    fake.limit = 10_000
    s = _runner(fake, K.load(path), big_pkg, Clock(dt.datetime(2026, 12, 23, 9, 0, tzinfo=UTC)), path).run()
    e = K.load(path)["ogeler"][0]
    assert e["durum"] == K.DONE and len(fake.uploads) == 1
    assert fake.videos[e["video_id"]].get("thumb")


def test_budget_ledger_stops_before_calling(big_pkg, tmp_path):
    path = tmp_path / "kuyruk.json"
    q = _queue(big_pkg, tmp_path)
    q["harcama"]["2026-12-22"] = 8800  # bugün başka işler 8.800 birim harcamış
    fake = QuotaGoogle()
    s = _runner(fake, q, big_pkg, Clock(T0), path).run()
    assert s["durdu"] == "tahmini bütçe" and not fake.calls
    assert len(s["ertelenen"]) == 3


def test_title_already_on_channel_is_not_uploaded_again(pkg, tmp_path):
    """Yükleme bitip kayıt yazılamadan iş kesilirse: kanaldaki başlık yeniden yüklemeyi engeller."""
    path = tmp_path / "kuyruk.json"
    q = _queue(pkg, tmp_path, only={"short-1-peak"})
    fake = QuotaGoogle(existing={"Short number 1 #shorts": "VAR1"})
    _runner(fake, q, pkg, Clock(T0), path).run()
    e = K.load(path)["ogeler"][0]
    assert e["video_id"] == "VAR1" and e["durum"] == K.DONE and not fake.uploads


def test_partial_results_import_only_missing_caption(pkg, tmp_path):
    (pkg / "yayin-sonucu.json").write_text(json.dumps({"videolar": {
        "short-2-billions": {"id": "z20", "tur": "short", "baslik": "Short number 2 #shorts",
                             "yayin_utc": "2026-12-26T11:00:00Z",
                             "uyarilar": ["pt altyazısı yüklenemedi: captions.insert: HTTP 403 quotaExceeded"]}}}))
    q = _queue(pkg, tmp_path, only={"short-2-billions"})
    e = q["ogeler"][0]
    assert e["durum"] == K.UPLOADED and e["video_id"] == "z20" and e["eksik"] == ["altyazi:pt"]
    assert K.entry_cost(e) == 400


def test_missed_publish_time_is_shifted_by_whole_days(pkg, tmp_path, monkeypatch):
    from hat.yayin import yukle
    monkeypatch.setattr(yukle, "CHUNK", 1024)
    path = tmp_path / "kuyruk.json"
    q = _queue(pkg, tmp_path, start="2026-12-23T02:00", only={"uzun-video"})
    late = dt.datetime(2026, 12, 23, 8, 20, tzinfo=UTC)  # 11:20 TR: 02:00 kaçtı
    assert K.plan(q, late)[0].late
    fake = QuotaGoogle()
    _runner(fake, q, pkg, Clock(late), path).run()
    e = K.load(path)["ogeler"][0]
    assert e["yayin_utc"] == "2026-12-23T23:00:00Z" and any("kaydırıldı" in n for n in e["notlar"])
    assert next(iter(fake.videos.values()))["body"]["status"]["publishAt"] == "2026-12-23T23:00:00Z"


def test_real_run_skips_entries_without_approval(pkg, tmp_path):
    path = tmp_path / "kuyruk.json"
    q = _queue(pkg, tmp_path)
    for e in q["ogeler"]:
        e["onay"] = ""
    fake = QuotaGoogle()
    s = _runner(fake, q, pkg, Clock(T0), path).run()
    assert len(s["atlanan"]) == 3 and not fake.calls


# ------------------------------------------------------------------ komut satırı ve iş akışı

def test_cli_add_status_and_dry_run_send_nothing(pkg, tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise AssertionError("deneme modunda ağ kullanılmamalı")
    monkeypatch.setattr(google.Transport, "request", boom)
    kq = str(tmp_path / "kuyruk.json")
    assert _cli(["kuyruk", "--kuyruk", kq, "ekle", str(pkg), "--dal", "paket/test", "--onay", "Ekrem: yayınla",
                 "--zaman", "2099-01-01T02:00"]) == 0
    assert _cli(["kuyruk", "--kuyruk", kq, "durum"]) == 0
    assert _cli(["kuyruk", "--kuyruk", kq, "dallar"]) == 0
    assert _cli(["kuyruk", "--kuyruk", kq, "calistir", "--paket", f"paket/test={pkg}"]) == 0
    out = capsys.readouterr().out
    assert "3 öğe eklendi" in out and "paket/test\n" in out and "Deneme" in out
    assert _cli(["kuyruk", "--kuyruk", kq, "iptal", "short-1-peak"]) == 0
    assert sum(e["durum"] == K.CANCELLED for e in K.load(Path(kq))["ogeler"]) == 1
    assert _cli(["kuyruk", "--kuyruk", kq, "calistir", "--paket", "bozuk"]) == 1


def test_kuyruk_workflow_is_dry_run_unless_explicit():
    text = (ROOT / ".github/workflows/kuyruk.yml").read_text()
    wf = yaml.safe_load(text)
    on = wf[True] if True in wf else wf["on"]
    assert on["workflow_dispatch"]["inputs"]["gercek"]["default"] is False
    assert wf["concurrency"]["group"] == "youtube-yukleme"  # yayinla.yml ile aynı kilit
    assert 'vars.KUYRUK_OTOMATIK' in text and '"$OTOMATIK" == "evet"' in text
    for line in text.splitlines():  # girdiler betiklere doğrudan gömülmez
        if "${{ inputs." in line:
            assert line.strip().split(":")[0] in {"GERCEK_GIRDI", "BUTCE"}


def test_rest_captions_queue_with_low_priority_after_uploads(big_pkg, tmp_path, monkeypatch):
    """Short yüklenince ar/de/fr … altyazıları düşük öncelikli ayrı iş olur; yeni yüklemelerin kotasını yemez."""
    from hat.yayin import yukle
    monkeypatch.setattr(yukle, "CHUNK", 1024)
    path = tmp_path / "kuyruk.json"
    q = _queue(big_pkg, tmp_path, only={"short-1-peak", "short-2-billions"})
    fake = QuotaGoogle(limit=1800)  # bir Short (1.250) + biraz altyazı sığar
    s = _runner(fake, q, big_pkg, Clock(T0), path).run()
    by = {e["kimlik"]: e for e in K.load(path)["ogeler"]}
    first = by["paket/test#short-1-peak"]
    assert first["durum"] == K.DONE
    rest = by["paket/test#short-1-peak#ceviri"]
    assert rest["oncelik"] == K.DUSUK and rest["video_id"] == first["video_id"]
    assert all(st.split(":")[1] not in ("en", "es", "pt") for st in rest["eksik"]) or not rest["eksik"]
    # ikinci Short yüklenmeden önce düşük öncelikli işe geçilmedi
    assert s["durdu"] == "quotaExceeded"
    assert by["paket/test#short-2-billions"]["durum"] != K.DONE
    assert len(rest["eksik"]) == 8  # hiçbiri gönderilmedi
    # ertesi gün: önce ikinci Short, sonra kalan altyazılar
    fake.reset()
    s = _runner(fake, K.load(path), big_pkg, Clock(dt.datetime(2026, 12, 23, 9, 0, tzinfo=UTC)), path).run()
    # ertesi gün: önce ikinci Short (normal öncelik), kalan kota düşük öncelikli altyazılara gider
    assert s["islenen"] == ["short-2-billions"] and "short-1-peak" in s["ertelenen"]
    by = {e["kimlik"]: e for e in K.load(path)["ogeler"]}
    assert by["paket/test#short-2-billions"]["durum"] == K.DONE
    assert 0 < 8 - len(by["paket/test#short-1-peak#ceviri"]["eksik"]) < 8  # bir kısmı gönderildi, kalanı ertelendi
    assert by["paket/test#short-1-peak#ceviri"]["sonraki_deneme_utc"] == "2026-12-24T08:10:00Z"
    assert len(by["paket/test#short-2-billions#ceviri"]["eksik"]) == 8
    # aynı iş ikinci kez eklenmez
    from hat.yayin import paket
    items = {i.key: i for i in paket.discover(big_pkg, use_probe=False)}
    q2 = K.load(path)
    assert K.add_rest_captions(q2, by["paket/test#short-1-peak"], items["short-1-peak"]) is None


def test_low_priority_sorts_last():
    a = {"dal": "paket/a", "tur": "short", "yayin_utc": "2026-12-29T11:00:00Z", "anahtar": "x", "oncelik": K.DUSUK}
    b = {"dal": "paket/b", "tur": "short", "yayin_utc": "2027-01-05T11:00:00Z", "anahtar": "y"}
    assert [e["anahtar"] for e in K.order([a, b])] == ["y", "x"]


def test_replacement_copy_uploads_despite_same_title_and_sorts_by_sira(pkg, tmp_path):
    """Yeni açılışlı kopya: kanalda aynı başlıklı eski kopya (yerine) varken de yüklenir, tarihsiz ve gizli."""
    path = tmp_path / "kuyruk.json"
    q = _queue(pkg, tmp_path, only={"short-1-peak"})
    e = q["ogeler"][0]
    e.update(yerine="ESKI1", yayin_utc=None, gizlilik="private", sira_utc="2026-12-30T23:00:00Z")
    fake = QuotaGoogle(existing={"Short number 1 #shorts": "ESKI1"})
    _runner(fake, q, pkg, Clock(T0), path).run()
    e = K.load(path)["ogeler"][0]
    assert e["video_id"] and e["video_id"] != "ESKI1" and len(fake.uploads) == 1
    body = fake.videos[e["video_id"]]["body"]
    assert body["status"]["privacyStatus"] == "private" and "publishAt" not in body["status"]
    # başka bir eski kimlikte (yerine eşleşmiyor) koruma sürer
    (pkg / "yayin-sonucu.json").unlink()
    (tmp_path / "b").mkdir()
    q2 = _queue(pkg, tmp_path / "b", only={"short-1-peak"})
    q2["ogeler"][0].update(yerine="BASKA")
    fake2 = QuotaGoogle(existing={"Short number 1 #shorts": "ESKI1"})
    fake2.videos["ESKI1"] = {}  # yerine eşleşmiyor: kanaldaki aynı başlıklı video yeni kopya sayılır, adımlar sürer
    _runner(fake2, q2, pkg, Clock(T0), tmp_path / "b" / "kuyruk.json").run()
    assert not fake2.uploads and K.load(tmp_path / "b" / "kuyruk.json")["ogeler"][0]["video_id"] == "ESKI1"
    a = {"dal": "d", "tur": "short", "yayin_utc": None, "sira_utc": "2026-12-30T23:00:00Z", "anahtar": "a"}
    b = {"dal": "d", "tur": "short", "yayin_utc": "2027-01-01T23:00:00Z", "anahtar": "b"}
    assert [x["anahtar"] for x in K.order([b, a])] == ["a", "b"]


def test_replacement_already_uploaded_is_adopted_with_steps(pkg, tmp_path):
    """Yeni kopya yüklenmiş ama kayıt yazılamamışsa (yarıda kesilen çalışma) ikinci kez yüklenmez; adımlar sürer."""
    path = tmp_path / "kuyruk.json"
    q = _queue(pkg, tmp_path, only={"short-1-peak"})
    q["ogeler"][0].update(yerine="ESKI1", yayin_utc=None, gizlilik="private")
    fake = QuotaGoogle(existing={"Short number 1 #shorts": "YENI1"})
    fake.videos["YENI1"] = {}
    _runner(fake, q, pkg, Clock(T0), path).run()
    e = K.load(path)["ogeler"][0]
    assert not fake.uploads and e["video_id"] == "YENI1" and e["durum"] == K.DONE
    assert any("yeni kopya kanalda zaten vardı" in n for n in e["notlar"])
    assert fake.videos["YENI1"].get("caption") and fake.videos["YENI1"].get("thumb")


def test_recent_uploads_keeps_newest_of_same_title():
    from hat.yayin.yukle import recent_uploads

    class C:
        def get(self, url, params, where=""):
            if url.endswith("/channels"):
                return {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}
            return {"items": [{"snippet": {"title": "T", "resourceId": {"videoId": v}}} for v in ("YENI", "ESKI")]}

    assert recent_uploads(C())["T"] == "YENI"

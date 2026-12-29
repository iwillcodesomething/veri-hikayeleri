"""V12: kota farkında, çok günlü yayın kuyruğu.

Sorun: YouTube Data API günlük kotası 10.000 birim ve Pasifik saatiyle gece yarısı (İstanbul 10:00/11:00)
sıfırlanıyor. Bir uzun video (yükleme + küçük resim + 11 altyazı) ~6.050, bir Short ~2.850 birim tutuyor; salı
paketinin 7 videosu tek güne sığmıyor. Şimdiye kadar kalan öğeler elle ya da tek seferlik hatırlatıcılarla ertesi
gün yeniden gönderildi.

Kuyruk bunu tek dosyada (`kuyruk.json`) tutar:

- Her öğe tek bir video adımlar hâlinde yürür: `video` → `altyazi:<dil>` … → `kucuk_resim`. Her adım bitince
  dosyaya yazılır; yarıda kesilen iş kaldığı adımdan sürer.
- `quotaExceeded` / `dailyLimitExceeded` gelince çalıştırma durur, öğe bir sonraki kota sıfırlanmasına
  (Pasifik gece yarısı + pay) ertelenir. `uploadLimitExceeded` (kanalın günlük yükleme sınırı) 24 saat erteler.
- Tahmini harcama günlük defterde tutulur; sığmayacak adım hiç denenmez (boşa istek ve hata yok).
- Çift yükleme olmaz: öğenin kendi kaydı, paketin `yayin-sonucu.json` dosyası ve kanaldaki son 50 başlık
  yüklemeden önce denetlenir; yüklenen video hemen her ikisine de yazılır.
- Yayın zamanı kaçarsa (yükleme ancak zamanından sonra mümkünse) zaman tam gün adımlarla ileri kaydırılır ve
  not düşülür; video asla zamanından önce herkese açılmaz.
- Gerçek yazma yalnız `onay` alanı dolu öğelerde ve `--gercek` ile yapılır (yayın aracıyla aynı kural).
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .google import ApiError, Client
from .kanal import KanalHatasi
from .paket import ISTANBUL, Entry, Item, discover, parse_time, schedule, video_body

SURUM = 1
DAILY_QUOTA = 10_000
DEFAULT_BUDGET = 9_000          # rapor, düzen ve yerelleştirme için ~1.000 birim pay
# videos.insert artık ayrı kova: günde 100 çağrı, her biri 1 (10.000 birimlik ortak kotadan düşmez).
# Kaynak: developers.google.com/youtube/v3/determine_quota_cost (son güncelleme 2026-12-03).
COST = {"video": 1, "kucuk_resim": 50, "altyazi": 400, "okuma": 1}
RESET_MARGIN = dt.timedelta(minutes=10)
MIN_LEAD = dt.timedelta(minutes=15)
QUOTA_REASONS = {"quotaExceeded", "dailyLimitExceeded"}
UPLOAD_LIMIT_REASONS = {"uploadLimitExceeded"}
SHORT_CAPTION_LANGS = ("es", "pt")  # yukle.py ile aynı: Short'lara önce en + es + pt
DUSUK = "dusuk"  # öncelik: kalan çeviri altyazıları, yalnız o günün yüklemelerinden artan kotayla
DONE, WAITING, UPLOADED, CANCELLED = "tamam", "bekliyor", "yuklendi", "iptal"

try:  # Pasifik saati (yaz saatiyle); zoneinfo yoksa kış saati (UTC−8) varsayılır
    from zoneinfo import ZoneInfo
    PACIFIC = ZoneInfo("America/Los_Angeles")
except Exception:  # pragma: no cover
    PACIFIC = dt.timezone(dt.timedelta(hours=-8), "PST")


class QuotaStop(RuntimeError):
    """Kota ya da yükleme sınırı doldu: çalıştırma durur, kalan iş sonraki güne kalır."""

    def __init__(self, reason: str, until: dt.datetime):
        self.reason, self.until = reason, until
        super().__init__(f"{reason}: {until:%Y-%m-%dT%H:%MZ} sonrasına ertelendi")


# ----------------------------------------------------------------------- zaman ve kota

def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def quota_day(t: dt.datetime) -> str:
    """Kotanın sayıldığı gün (Pasifik takvim günü)."""
    return t.astimezone(PACIFIC).date().isoformat()


def next_reset(t: dt.datetime) -> dt.datetime:
    """t'den sonraki ilk Pasifik gece yarısı (UTC) + pay."""
    local = t.astimezone(PACIFIC)
    midnight = dt.datetime.combine(local.date() + dt.timedelta(days=1), dt.time(0), tzinfo=PACIFIC)
    return midnight.astimezone(dt.timezone.utc) + RESET_MARGIN


def _iso(t: dt.datetime | None) -> str | None:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def _parse(s: str | None) -> dt.datetime | None:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def _tr(t: dt.datetime | None) -> str:
    return t.astimezone(ISTANBUL).strftime("%d.%m %H:%M TR") if t else "-"


# ----------------------------------------------------------------------- kuyruk dosyası

def load(path: Path) -> dict:
    path = Path(path)
    if path.is_file():
        q = json.loads(path.read_text(encoding="utf-8"))
    else:
        q = {}
    q.setdefault("surum", SURUM)
    q.setdefault("ogeler", [])
    q.setdefault("harcama", {})
    return q


def save(path: Path, q: dict) -> None:
    # defterde yalnız son 14 gün kalsın
    days = sorted(q.get("harcama", {}))
    for d in days[:-14]:
        q["harcama"].pop(d, None)
    Path(path).write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def steps_for(item: Item) -> list[str]:
    """Bir videonun yükleme sonrası adımları (videonun kendisi hariç)."""
    out = []
    if item.srt:
        out.append(f"altyazi:{item.lang}")
    langs = sorted(item.extra_srts)
    if item.kind == "short":
        langs = [lg for lg in langs if lg in SHORT_CAPTION_LANGS]
    out += [f"altyazi:{lg}" for lg in langs]
    if item.thumb:
        out.append("kucuk_resim")
    return out


def step_cost(step: str) -> int:
    return COST[step.split(":")[0]]


def entry_cost(e: dict) -> int:
    rest = sum(step_cost(s) for s in e.get("eksik", []))
    return rest + (COST["video"] if e["durum"] == WAITING else 0)


_WARN_CAPTION = re.compile(r"^(?:([a-z]{2}(?:-[A-Z]{2})?) )?altyazısı? yüklenemedi")


def _missing_from_warnings(rec: dict) -> list[str]:
    """Yayın aracının sonuç kaydındaki uyarılardan eksik kalan adımlar ("pt altyazısı yüklenemedi: …")."""
    out = []
    for w in rec.get("uyarilar", []):
        m = _WARN_CAPTION.match(w)
        if m:
            out.append(f"altyazi:{m.group(1) or 'en'}")
        elif w.startswith("küçük resim yüklenemedi"):
            out.append("kucuk_resim")
    return out


def add(q: dict, folder: Path, branch: str, approval: str, start: dt.datetime | None, plan: str = "v3",
        gap_hours: float = 24.0, only: set[str] | None = None, privacy: str | None = None,
        now: dt.datetime | None = None) -> list[dict]:
    """Paketin öğelerini kuyruğa ekler. Daha önce yüklenmiş öğeler (paketin yayin-sonucu.json'ı) yeniden
    yüklenmez; yalnız uyarılarda eksik kalan adımları (örn. 'pt altyazısı yüklenemedi') kuyruğa girer."""
    if not re.fullmatch(r"paket/[A-Za-z0-9._-]+", branch):
        raise ValueError(f"geçersiz paket dalı: {branch}")
    if start is None and privacy not in ("private", "unlisted"):
        raise ValueError("zaman ya da private/unlisted gizlilik gerekli (kuyruk herkese açık anında yayın yapmaz)")
    now = now or utcnow()
    items = discover(folder, use_probe=False)
    if only:
        unknown = only - {i.key for i in items}
        if unknown:
            raise ValueError("pakette olmayan öğe: " + ", ".join(sorted(unknown)))
    # takvim bütün paket üzerinden kurulur ki --yalniz ile seçilenler de doğru günlerine düşsün
    entries = schedule(items, start, plan, privacy, gap_hours)
    results = _load_results(folder)
    existing = {e["kimlik"] for e in q["ogeler"]}
    added = []
    for en in entries:
        it = en.item
        if only and it.key not in only:
            continue
        kimlik = f"{branch}#{it.key}"
        if kimlik in existing:
            continue
        rec = results.get(it.key)
        row = {
            "kimlik": kimlik, "dal": branch, "anahtar": it.key, "tur": it.kind, "baslik": it.title,
            "yayin_utc": _iso(en.publish_at), "gizlilik": en.privacy, "onay": approval.strip(),
            "durum": WAITING, "video_id": None, "eksik": steps_for(it), "sonraki_deneme_utc": None,
            "deneme": 0, "notlar": [], "eklendi_utc": _iso(now), "kanal": it.kanal,
        }
        if rec:
            row.update(durum=UPLOADED, video_id=rec["id"], eksik=_missing_from_warnings(rec),
                       yayin_utc=rec.get("yayin_utc") or row["yayin_utc"])
            row["notlar"].append("paket sonucunda zaten yüklü; yalnız eksik adımlar kuyrukta")
            if not row["eksik"]:
                row["durum"] = DONE
        q["ogeler"].append(row)
        added.append(row)
    return added


def _load_results(folder: Path) -> dict:
    p = Path(folder) / "yayin-sonucu.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8")).get("videolar", {})
    return {}


def pending(q: dict) -> list[dict]:
    return [e for e in q["ogeler"] if e["durum"] in (WAITING, UPLOADED)]


def order(entries: list[dict]) -> list[dict]:
    """Paket paket, en erken yayın zamanı önce; paket içinde uzun video önce (Short açıklamasındaki bağlantı için)."""
    far = "9999"
    first = {}
    for e in entries:
        first[e["dal"]] = min(first.get(e["dal"], far), _sira(e) or far)
    # Düşük öncelikli işler (Short'ların kalan çeviri altyazıları) hep en sonda: yüklemelerin kotasını yemez.
    return sorted(entries, key=lambda e: (e.get("oncelik") == DUSUK, first[e["dal"]], e["dal"], e["tur"] != "long",
                                          _sira(e) or far, e["anahtar"]))


def _sira(e: dict) -> str | None:
    """Sıralama zamanı: tarihsiz (gizli) yüklenen yedek kopyalar `sira_utc` ile yerini bilir."""
    return e.get("sira_utc") or e.get("yayin_utc")


# ----------------------------------------------------------------------- plan (salt okunur)

@dataclass
class PlanRow:
    entry: dict
    day: str          # Pasifik kota günü
    start: dt.datetime  # o günün en erken deneme anı
    late: bool        # yayın zamanından önce yüklenemeyecek


def plan(q: dict, now: dt.datetime | None = None, budget: int = DEFAULT_BUDGET) -> list[PlanRow]:
    """Bekleyen işleri kota günlerine dağıtır (hiçbir istek göndermez)."""
    now = now or utcnow()
    spent: dict[str, int] = dict(q.get("harcama", {}))
    rows = []
    for e in order(pending(q)):
        t = max(now, _parse(e.get("sonraki_deneme_utc")) or now)
        cost = entry_cost(e)
        for _ in range(60):
            day = quota_day(t)
            if spent.get(day, 0) + cost <= budget or cost > budget:
                break
            t = next_reset(t)
        spent[day] = spent.get(day, 0) + cost
        pub = _parse(e.get("yayin_utc"))
        late = e["durum"] == WAITING and pub is not None and t + MIN_LEAD > pub
        rows.append(PlanRow(e, day, t, late))
    return rows


def describe(q: dict, now: dt.datetime | None = None, budget: int = DEFAULT_BUDGET) -> str:
    now = now or utcnow()
    rows = plan(q, now, budget)
    today = quota_day(now)
    lines = [f"Kuyruk: {len(pending(q))} bekleyen öğe, bugün (kota günü {today}) tahmini harcama "
             f"{q.get('harcama', {}).get(today, 0)} / {budget} birim. Sonraki sıfırlanma {_tr(next_reset(now))}.", ""]
    if not rows:
        lines.append("Bekleyen iş yok.")
    for r in rows:
        e = r.entry
        what = "video + " + ", ".join(e["eksik"]) if e["durum"] == WAITING else "yalnız " + ", ".join(e["eksik"])
        flag = "  ⚠ yayın zamanından önce sığmıyor, zaman kaydırılacak" if r.late else ""
        if e.get("oncelik") == DUSUK:
            what += " (düşük öncelik, yüklemelerden artan kotayla)"
        lines.append(f"- {e['anahtar']} ({e['dal']}): {what}; ~{entry_cost(e)} birim; "
                     f"en erken {_tr(r.start)}; yayın {_tr(_parse(e.get('yayin_utc')))}{flag}")
    done = [e for e in q["ogeler"] if e["durum"] == DONE]
    if done:
        lines += ["", f"Biten: {len(done)} öğe (" + ", ".join(f"{e['anahtar']}={e['video_id']}" for e in done[-8:]) + ")"]
    return "\n".join(lines)


# ----------------------------------------------------------------------- çalıştırma

def _shift_publish(e: dict, now: dt.datetime, log) -> None:
    pub = _parse(e.get("yayin_utc"))
    if not pub or pub >= now + MIN_LEAD:
        return
    new = pub
    while new < now + MIN_LEAD:
        new += dt.timedelta(days=1)
    e["yayin_utc"] = _iso(new)
    note = f"yayın zamanı {_tr(pub)} → {_tr(new)} kaydırıldı (yükleme ancak şimdi yapılabildi)"
    e["notlar"].append(note)
    log(f"{e['anahtar']}: {note}")


def _quota_until(err: ApiError, now: dt.datetime) -> dt.datetime | None:
    if err.reason in QUOTA_REASONS:
        return next_reset(now)
    if err.reason in UPLOAD_LIMIT_REASONS:
        return now + dt.timedelta(hours=24)
    return None


class Runner:
    """Kuyruğu yürütür. `packages`: dal → paket klasörü (iş akışı dalları indirip birleştirir)."""

    def __init__(self, client: Client | None, q: dict, packages: dict[str, Path], save_cb, real: bool = False,
                 budget: int = DEFAULT_BUDGET, now=utcnow, log=print, thumb_wait_min: float = 20.0,
                 synthetic: bool = False, client_for=None):
        """`client_for(kanal)`: kanal başına istemci (ana/global, ortak kota defteri). Yoksa yalnız `client` (ana)."""
        self.client, self.q, self.packages, self.save_cb = client, q, packages, save_cb
        self._clients = {"ana": client} if client is not None else {}
        self._client_for = client_for
        self._kanal_ok: dict[str, str | None] = {}  # kanal → None (denetlendi) ya da hata metni
        self.real, self.budget, self.now, self.log = real, budget, now, log
        self.thumb_wait_min, self.synthetic = thumb_wait_min, synthetic
        self._channel: dict[str, str] | None = None
        self._channels: dict[str, dict[str, str]] = {}
        self._items: dict[str, dict[str, Item]] = {}

    # --- defter
    def _spent(self) -> int:
        return self.q["harcama"].get(quota_day(self.now()), 0)

    def _charge(self, units: int) -> None:
        d = quota_day(self.now())
        self.q["harcama"][d] = self.q["harcama"].get(d, 0) + units

    def _fits(self, units: int) -> bool:
        return self._spent() + units <= self.budget

    def _call(self, units: int, fn, *a, **k):
        try:
            out = fn(*a, **k)
        except ApiError as err:
            until = _quota_until(err, self.now())
            self._charge(1)
            if until:
                if err.reason in QUOTA_REASONS:  # bugün başka deneme yapılmasın
                    d = quota_day(self.now())
                    self.q["harcama"][d] = max(self.q["harcama"].get(d, 0), self.budget)
                raise QuotaStop(err.reason, until) from err
            raise
        self._charge(units)
        return out

    # --- paket
    def _item(self, e: dict) -> Item | None:
        folder = self.packages.get(e["dal"])
        if folder is None:
            return None
        if e["dal"] not in self._items:
            self._items[e["dal"]] = {i.key: i for i in discover(folder, use_probe=False)}
        return self._items[e["dal"]].get(e["anahtar"])

    def _results_path(self, e: dict) -> Path | None:
        folder = self.packages.get(e["dal"])
        return Path(folder) / "yayin-sonucu.json" if folder else None

    def _record_result(self, e: dict, extra: dict | None = None) -> None:
        """Paketin yayin-sonucu.json'ına yazar: yayın aracı (`hat yayinla`) da aynı öğeyi yeniden yüklemez."""
        from .yukle import load_results, save_results
        p = self._results_path(e)
        if not p:
            return
        res = load_results(p)
        rec = res.setdefault("videolar", {}).setdefault(e["anahtar"], {})
        rec.update({"id": e["video_id"], "tur": e["tur"], "baslik": e["baslik"], "gizlilik": e["gizlilik"],
                    "yayin_utc": e.get("yayin_utc"), "studio": f"https://studio.youtube.com/video/{e['video_id']}/edit",
                    "kuyruk": True, **(extra or {})})
        save_results(p, res)

    def _long_id(self, e: dict) -> str | None:
        for o in self.q["ogeler"]:
            if o["dal"] == e["dal"] and o["tur"] == "long" and o.get("video_id"):
                return o["video_id"]
        p = self._results_path(e)
        if p and p.is_file():
            for rec in json.loads(p.read_text(encoding="utf-8")).get("videolar", {}).values():
                if rec.get("tur") == "long" and rec.get("id"):
                    return rec["id"]
        return None

    def _on_channel(self) -> dict[str, str]:
        from .yukle import recent_uploads
        k = getattr(self, "_kanal", "ana")
        if k not in self._channels:
            self._channels[k] = self._call(2 * COST["okuma"], recent_uploads, self.client)
        return self._channels[k]

    def _use_channel(self, e: dict, item: Item) -> None:
        """Öğenin kanalının istemcisini seçer; ilk kullanımda token'ın kanal kimliğini denetler."""
        from .kanal import dogrula
        k = e.get("kanal") or "ana"
        if item.kanal != k:
            raise KanalHatasi(f"kuyruk öğesi {k!r}, paket {item.kanal!r} kanalı için: yükleme yapılmadı")
        if k not in self._kanal_ok:
            try:
                if k not in self._clients:
                    if not self._client_for:
                        raise KanalHatasi(f"{k!r} kanalı için istemci yok")
                    self._clients[k] = self._client_for(k)
                self.client, self._kanal = self._clients[k], k
                kimlik = self._call(2 * COST["okuma"], dogrula, self.client, k)
                self.log(f"Kanal denetimi: {k} = {kimlik}")
                self._kanal_ok[k] = None
            except QuotaStop:
                raise
            except Exception as err:  # noqa: BLE001 - eksik sır, yanlış token, okuma hatası: o kanala hiçbir şey
                self._kanal_ok[k] = str(err)
        if self._kanal_ok[k]:
            raise KanalHatasi(self._kanal_ok[k])
        self.client, self._kanal = self._clients[k], k

    # --- adımlar
    def _upload_video(self, e: dict, item: Item) -> None:
        from .yukle import resumable_upload
        # 1) paket sonucu  2) kanaldaki başlıklar: ikisinde de varsa yükleme yok
        p = self._results_path(e)
        prev = _load_results(p.parent).get(e["anahtar"]) if p else None
        if prev and prev.get("id"):
            e.update(video_id=prev["id"], durum=UPLOADED, eksik=_missing_from_warnings(prev))
            e["notlar"].append("paket sonucunda zaten yüklüydü; yeniden yüklenmedi")
            self.log(f"{e['anahtar']}: paket sonucunda var ({prev['id']}), yeniden yüklenmedi")
            return
        vid = self._on_channel().get(e["baslik"])
        if vid and vid == e.get("yerine"):
            # Yenisiyle değiştirilecek eski kopya aynı başlığı taşıyor: bu öğe bilerek yeni kopya yükler.
            # Eski kopyayı silmek kuyruğun işi değildir (ayrı, elle çalıştırılan değişim aracı).
            self.log(f"{e['anahtar']}: kanaldaki aynı başlıklı {vid} değiştirilecek eski kopya; yeni kopya yükleniyor")
            vid = None
        if vid and e.get("yerine"):
            # Yeni kopya daha önce yüklenmiş ama kayıt yazılamamış (ör. çalışma yarıda kesildi): yeniden
            # yükleme yok; altyazı ve kapak adımları yenide yapılmamış olabileceği için listede kalır.
            e.update(video_id=vid, durum=UPLOADED)
            e["notlar"].append("yeni kopya kanalda zaten vardı; yeniden yüklenmedi, kalan adımlar sürüyor")
            self._record_result(e, {"not": "yeni kopya kanalda zaten vardı"})
            self.log(f"{e['anahtar']}: yeni kopya kanalda var ({vid}), yeniden yüklenmedi")
            return
        if vid:
            e.update(video_id=vid, durum=UPLOADED, eksik=[])
            e["notlar"].append("kanalda aynı başlıklı video vardı; yeniden yüklenmedi, adımlar atlandı")
            self._record_result(e, {"not": "kanalda zaten vardı"})
            self.log(f"{e['anahtar']}: kanalda aynı başlık var ({vid}), yeniden yüklenmedi")
            return
        _shift_publish(e, self.now(), self.log)
        pub = _parse(e.get("yayin_utc"))
        entry = Entry(item, e["gizlilik"], pub)
        body = video_body(item, entry, self.synthetic, self._long_id(e) if item.kind == "short" else None)
        self.log(f"{e['anahtar']}: yükleniyor …")
        video = self._call(COST["video"], resumable_upload, self.client, item.video, body, log=self.log)
        e.update(video_id=video["id"], durum=UPLOADED, yuklendi_utc=_iso(self.now()))
        self._record_result(e, {"yuklendi_utc": e["yuklendi_utc"]})
        self.save_cb()

    def _do_step(self, e: dict, item: Item, step: str) -> None:
        from ..diller import LANGS
        from .yukle import insert_caption, set_thumbnail, wait_processed
        vid = e["video_id"]
        if step.startswith("altyazi:"):
            lang = step.split(":", 1)[1]
            path = item.srt if lang == item.lang else item.extra_srts.get(lang)
            if not path:
                e["notlar"].append(f"{lang} altyazı dosyası pakette yok; adım düşürüldü")
                return
            name = "English" if lang == "en" else LANGS.get(lang, lang)
            self._call(COST["altyazi"], insert_caption, self.client, vid, path, language=lang, name=name)
        elif step == "kucuk_resim":
            if not item.thumb:
                return
            if item.kind == "short":
                wait_processed(self.client, vid, self.thumb_wait_min)
            self._call(COST["kucuk_resim"], set_thumbnail, self.client, vid, item.thumb)

    def run_entry(self, e: dict) -> None:
        item = self._item(e)
        if item is None:
            e["notlar"].append("paket klasörü ya da öğe bulunamadı; atlandı")
            self.log(f"{e['anahtar']}: paket bulunamadı ({e['dal']}), atlandı")
            return
        if e["durum"] == WAITING:
            # Video ayrı kovada; uzun videoda en az İngilizce altyazı aynı gün sığmalı.
            if not self._fits(entry_cost(e) if e["tur"] == "short" else COST["video"] + COST["altyazi"]):
                raise QuotaStop("tahmini bütçe", next_reset(self.now()))
        if e["eksik"] or e["durum"] == WAITING:
            self._use_channel(e, item)
        if e["durum"] == WAITING:
            self._upload_video(e, item)
        while e["eksik"]:
            step = e["eksik"][0]
            if not self._fits(step_cost(step)):
                raise QuotaStop("tahmini bütçe", next_reset(self.now()))
            try:
                self._do_step(e, item, step)
            except QuotaStop:
                raise
            except ApiError as err:
                e["notlar"].append(f"{step} başarısız: {err}")
                self.log(f"{e['anahtar']}: {step} başarısız ({err}); adım düşürüldü")
            e["eksik"].pop(0)
            self.save_cb()
        e["durum"] = DONE
        e["sonraki_deneme_utc"] = None
        self.log(f"{e['anahtar']}: tamam → {e['video_id']}")
        self._queue_rest_captions(e, item)

    def _queue_rest_captions(self, e: dict, item: Item) -> None:
        """Kuyruğun yüklediği bir Short'un paketteki öbür çeviri altyazıları (ar, de, fr …) düşük öncelikli ayrı
        bir iş olarak kuyruğa girer: yüklemelerden artan kotayla sonraki çalıştırmalarda tamamlanır."""
        if e["tur"] != "short" or e.get("oncelik") or not e.get("yuklendi_utc") or not e.get("video_id"):
            return
        rest = add_rest_captions(self.q, e, item)
        if rest:
            self.log(f"{e['anahtar']}: {len(rest['eksik'])} çeviri altyazısı düşük öncelikle kuyrukta")

    def run(self) -> dict:
        now = self.now()
        due = [e for e in order(pending(self.q)) if not e.get("sonraki_deneme_utc") or _parse(e["sonraki_deneme_utc"]) <= now]
        summary = {"islenen": [], "ertelenen": [], "atlanan": [], "durdu": None}
        if not self.real:
            self.log("Deneme: hiçbir istek gönderilmez. Sıra:")
            self.log(describe(self.q, now, self.budget))
            return summary
        for e in due:
            if not e.get("onay"):
                e["notlar"].append("onay kaydı yok; gerçek yükleme yapılmadı")
                summary["atlanan"].append(e["anahtar"])
                continue
            e["deneme"] = e.get("deneme", 0) + 1
            try:
                self.run_entry(e)
                summary["islenen"].append(e["anahtar"])
            except KanalHatasi as err:
                e["notlar"].append(f"kanal denetimi: {err}")
                summary["atlanan"].append(e["anahtar"])
                self.log(f"{e['anahtar']}: atlandı ({err})")
            except QuotaStop as stop:
                summary["durdu"] = stop.reason
                for o in due[due.index(e):]:
                    if o["durum"] in (WAITING, UPLOADED) and o.get("onay"):
                        o["sonraki_deneme_utc"] = _iso(stop.until)
                        summary["ertelenen"].append(o["anahtar"])
                self.log(f"Durdu ({stop.reason}); kalan {len(summary['ertelenen'])} öğe {_tr(stop.until)} "
                         "sonrasına ertelendi.")
                break
            finally:
                self.save_cb()
        return summary


def rest_caption_steps(item: Item) -> list[str]:
    """Short'un ilk yüklemede gönderilmeyen çeviri altyazıları (en/es/pt dışındakiler)."""
    if item.kind != "short":
        return []
    return [f"altyazi:{lg}" for lg in sorted(item.extra_srts) if lg not in SHORT_CAPTION_LANGS]


def add_rest_captions(q: dict, e: dict, item: Item, now: dt.datetime | None = None) -> dict | None:
    """Yüklenmiş bir Short için düşük öncelikli çeviri altyazısı işi ekler (aynısı varsa eklemez)."""
    steps = rest_caption_steps(item)
    kimlik = f"{e['kimlik']}#ceviri"
    if not steps or not e.get("video_id") or any(o["kimlik"] == kimlik for o in q["ogeler"]):
        return None
    row = {"kimlik": kimlik, "dal": e["dal"], "anahtar": e["anahtar"], "tur": "short", "baslik": e["baslik"],
           "yayin_utc": e.get("yayin_utc"), "gizlilik": e.get("gizlilik"), "onay": e.get("onay", ""),
           "durum": UPLOADED, "video_id": e["video_id"], "eksik": steps, "sonraki_deneme_utc": None,
           "deneme": 0, "oncelik": DUSUK, "notlar": ["paketteki kalan çeviri altyazıları; düşük öncelik"],
           "eklendi_utc": _iso(now or utcnow())}
    q["ogeler"].append(row)
    return row


def due_branches(q: dict, now: dt.datetime | None = None) -> list[str]:
    now = now or utcnow()
    out = []
    for e in pending(q):
        nxt = _parse(e.get("sonraki_deneme_utc"))
        if (not nxt or nxt <= now) and e["dal"] not in out:
            out.append(e["dal"])
    return out


def parse_package_args(values: list[str]) -> dict[str, Path]:
    out = {}
    for v in values:
        dal, sep, folder = v.partition("=")
        if not sep or not dal or not folder:
            raise ValueError(f"--paket DAL=KLASÖR biçiminde olmalı: {v}")
        out[dal] = Path(folder)
    return out


def parse_start(text: str | None) -> dt.datetime | None:
    return parse_time(text) if text else None

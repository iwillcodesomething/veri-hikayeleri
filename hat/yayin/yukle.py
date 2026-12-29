"""Paketi YouTube'a yükler: video (sürdürülebilir yükleme), küçük resim, altyazı, zamanlama.

Aynı paket iki kez çalıştırılırsa videolar iki kez yüklenmez: her yüklenen video
`yayin-sonucu.json` dosyasına yazılır ve kanalın son yüklemelerinde aynı başlık
varsa o öğe atlanır.
"""
from __future__ import annotations

import datetime as dt
import json
import mimetypes
import uuid
from pathlib import Path

from .google import API, UPLOAD, ApiError, Client
from .paket import Entry, upload_parts, video_body

from ..diller import LANGS as LANG_NAMES  # V11: 10 dil
SHORT_CAPTION_LANGS = 2  # captions.insert 400 birim: Short'lara en fazla bu kadar çeviri altyazısı (kota)
CHUNK = 32 * 256 * 1024 * 4  # 32 MiB, 256 KiB'nin katı olmalı


def _range_end(headers: dict) -> int:
    rng = headers.get("range", "")  # "bytes=0-1234"
    if not rng:
        return -1
    return int(rng.split("-")[-1])


def resumable_upload(client: Client, path: Path, body: dict, log=print, chunk: int = CHUNK,
                     max_failures: int = 8) -> dict:
    total = path.stat().st_size
    init = client.call(
        "POST", f"{UPLOAD}/videos", params={"uploadType": "resumable", "part": upload_parts(body)},
        json_body=body, headers={"X-Upload-Content-Length": str(total), "X-Upload-Content-Type": "video/mp4"},
        where="videos.insert (başlat)")
    session = init.headers.get("location")
    if not session:
        raise RuntimeError("YouTube yükleme oturumu adresi vermedi")
    sent = 0
    failures = 0
    with path.open("rb") as f:
        while True:
            f.seek(sent)
            data = f.read(chunk)
            end = sent + len(data) - 1
            r = client.call("PUT", session, data=data, ok=(200, 201, 308, 500, 502, 503, 504), retries=0,
                            headers={"Content-Type": "video/mp4", "Content-Range": f"bytes {sent}-{end}/{total}"},
                            where="videos.insert (parça)")
            if r.status in (200, 201):
                return r.json()
            if r.status == 308:
                sent = _range_end(r.headers) + 1
                failures = 0
                log(f"  yüklendi: {sent / total:5.1%}")
                continue
            failures += 1
            if failures > max_failures:
                raise ApiError(r.status, r.body, "videos.insert (parça, çok sayıda hata)")
            client.sleep(min(60, 2 ** failures))
            q = client.call("PUT", session, data=b"", ok=(200, 201, 308), retries=3,
                            headers={"Content-Range": f"bytes */{total}"}, where="videos.insert (durum)")
            if q.status in (200, 201):
                return q.json()
            sent = _range_end(q.headers) + 1


def set_thumbnail(client: Client, video_id: str, path: Path) -> None:
    ctype = mimetypes.guess_type(path.name)[0] or "image/png"
    client.call("POST", f"{UPLOAD}/thumbnails/set", params={"videoId": video_id, "uploadType": "media"},
                data=path.read_bytes(), headers={"Content-Type": ctype}, where="thumbnails.set")


def insert_caption(client: Client, video_id: str, path: Path, language: str = "en", name: str = "English") -> dict:
    boundary = "hat-" + uuid.uuid4().hex
    meta = json.dumps({"snippet": {"videoId": video_id, "language": language, "name": name, "isDraft": False}})
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
            f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + path.read_bytes() + \
        f"\r\n--{boundary}--\r\n".encode()
    return client.call("POST", f"{UPLOAD}/captions", params={"uploadType": "multipart", "part": "snippet"},
                       data=body, headers={"Content-Type": f"multipart/related; boundary={boundary}"},
                       where="captions.insert").json()


def processing_status(client: Client, video_id: str) -> str:
    d = client.get(f"{API}/videos", {"part": "processingDetails,status", "id": video_id}, where="videos.list")
    items = d.get("items", [])
    if not items:
        return "missing"
    return items[0].get("processingDetails", {}).get("processingStatus", "processing")


def wait_processed(client: Client, video_id: str, minutes: float, interval: float = 30.0) -> str:
    waited = 0.0
    while True:
        st = processing_status(client, video_id)
        if st in ("succeeded", "failed", "terminated") or waited >= minutes * 60:
            return st
        client.sleep(interval)
        waited += interval


def recent_uploads(client: Client) -> dict[str, str]:
    """Kanalın son 50 yüklemesi: başlık → video kimliği (çift yüklemeyi önlemek için)."""
    ch = client.get(f"{API}/channels", {"part": "contentDetails", "mine": "true"}, where="channels.list")
    if not ch.get("items"):
        raise RuntimeError("Bu hesaba bağlı YouTube kanalı bulunamadı (yetki doğru hesapla mı verildi?)")
    pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    d = client.get(f"{API}/playlistItems", {"part": "snippet", "playlistId": pl, "maxResults": 50},
                   where="playlistItems.list")
    out: dict[str, str] = {}
    for it in d.get("items", []):  # en yeni önce gelir; aynı başlıkta en yenisi kalır
        out.setdefault(it["snippet"]["title"], it["snippet"]["resourceId"]["videoId"])
    return out


def load_results(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"videolar": {}}


def save_results(path: Path, res: dict) -> None:
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def publish(client: Client, entries: list[Entry], result_path: Path, synthetic: bool = False,
            thumb_wait_min: float = 20.0, log=print) -> dict:
    res = load_results(result_path)
    done = res.setdefault("videolar", {})
    on_channel = recent_uploads(client)
    long_id = next((v["id"] for v in done.values() if v.get("tur") == "long"), None)
    checked = False
    # Uzun video önce yüklenir ki her Short açıklamasına "Full story" bağlantısı girebilsin (FORMAT-V3 §2).
    for e in sorted(entries, key=lambda e: e.item.kind != "long"):
        it = e.item
        if it.key in done:
            log(f"{it.key}: daha önce yüklenmiş ({done[it.key]['id']}), atlandı")
            continue
        if it.title in on_channel:
            vid = on_channel[it.title]
            log(f"{it.key}: kanalda aynı başlıklı video var ({vid}), yeniden yüklenmedi")
            done[it.key] = {"id": vid, "tur": it.kind, "baslik": it.title, "not": "kanalda zaten vardı"}
            if it.kind == "long":
                long_id = vid
            save_results(result_path, res)
            continue
        if not checked:  # ilk yüklemeden önce: paketin kanalı = token'ın kanalı (uyuşmazsa hiçbir şey yüklenmez)
            from .kanal import KanalHatasi, dogrula
            token_kanal = getattr(client.creds, "kanal", "ana")
            if it.kanal != token_kanal:
                raise KanalHatasi(f"paket {it.kanal!r} kanalı için, token {token_kanal!r} kanalının: yükleme yapılmadı")
            log(f"Kanal denetimi: {it.kanal} = {dogrula(client, it.kanal)}")
            checked = True
        log(f"{it.key}: yükleniyor ({it.video.stat().st_size / 1e6:.1f} MB) …")
        video = resumable_upload(client, it.video, video_body(it, e, synthetic, long_id), log=log)
        vid = video["id"]
        rec = {"id": vid, "tur": it.kind, "baslik": it.title, "gizlilik": e.privacy,
               "yayin_utc": e.publish_at.strftime("%Y-%m-%dT%H:%M:%SZ") if e.publish_at else None,
               "studio": f"https://studio.youtube.com/video/{vid}/edit",
               "yuklendi_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "uyarilar": []}
        done[it.key] = rec
        save_results(result_path, res)
        if it.kind == "long":
            long_id = vid
        if it.srt:
            try:
                insert_caption(client, vid, it.srt, language=it.lang,
                               name="English" if it.lang == "en" else LANG_NAMES.get(it.lang, it.lang))
                rec["altyazi"] = True
            except ApiError as err:
                rec["uyarilar"].append(f"altyazı yüklenemedi: {err}")
        extra = sorted(it.extra_srts.items())
        if it.kind == "short":   # günlük kota 10.000, altyazı başına 400: Short'larda yerel başlık yeter
            extra = [(lg, pth) for lg, pth in extra if lg in ("es", "pt")][:SHORT_CAPTION_LANGS]
        for lang, path in extra:
            try:
                insert_caption(client, vid, path, language=lang, name=LANG_NAMES.get(lang, lang))
                rec.setdefault("ceviri_altyazi", []).append(lang)
            except ApiError as err:
                rec["uyarilar"].append(f"{lang} altyazısı yüklenemedi: {err}")
        if it.thumb:
            # Short'larda küçük resim yalnız işleme bittikten sonra kabul edilir.
            if it.kind == "short":
                st = wait_processed(client, vid, thumb_wait_min)
                if st != "succeeded":
                    rec["uyarilar"].append(f"video işlenmesi {thumb_wait_min:g} dakikada bitmedi ({st}); "
                                           "küçük resim yine de denendi")
            try:
                set_thumbnail(client, vid, it.thumb)
                rec["kucuk_resim"] = True
            except ApiError as err:
                hint = " (kanal telefonla doğrulanmamış olabilir)" if err.status == 403 else ""
                rec["uyarilar"].append(f"küçük resim yüklenemedi: {err}{hint}")
        save_results(result_path, res)
        log(f"{it.key}: tamam → {rec['studio']}" + ("".join(f"\n  uyarı: {w}" for w in rec["uyarilar"])))
    return res

"""V11: yayımlanmış videolara çeviri altyazıları ve yerelleştirilmiş başlık/açıklama ekler.

Varsayılan deneme: yalnız okur (videos.list, captions.list) ve planı yazar. `--gercek` ile:
  videos.update (part=snippet,localizations)  — 50 birim; İngilizce başlık/açıklama/etiketler olduğu gibi kalır
  captions.insert                              — dil başına 400 birim (günlük kota 10.000)
Kanalda o dilde altyazı zaten varsa yeniden yüklenmez. Kota sınırını aşacak altyazılar sonraki çalıştırmaya kalır.

Dublaj ses kanalı API'de yok; o Studio'dan eklenir (docs/DUBLAJ.md).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .google import API, Client
from .paket import localized
from .yukle import LANG_NAMES, insert_caption

COST_UPDATE, COST_CAPTION, COST_LIST = 50, 400, 50
DEFAULT_QUOTA = 8000


def files_for(folder: Path, key: str) -> tuple[dict, dict[str, Path]]:
    loc_file = folder / f"{key}-yerel.json"
    locs = json.loads(loc_file.read_text(encoding="utf-8")) if loc_file.is_file() else {}
    srts = {}
    for p in sorted(folder.glob(f"{key}-altyazi.*.srt")):
        lang = p.name[len(key) + len("-altyazi."):-len(".srt")]
        if lang != "en" and re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", lang):
            srts[lang] = p
    return locs, srts


def plan(client: Client, folder: Path, ids: dict[str, str], quota: int = DEFAULT_QUOTA,
         captions: bool = True) -> dict:
    """ids: paket anahtarı → video kimliği. Dönen plan yalnız eksikleri içerir."""
    out = {"videolar": [], "kota": 0, "kalan_altyazi": []}
    used = 0
    for key, vid in ids.items():
        locs, srts = files_for(folder, key)
        r = client.get(f"{API}/videos", {"part": "snippet,localizations", "id": vid}, where="videos.list")
        used += 1
        items = r.get("items") or []
        if not items:
            out["videolar"].append({"anahtar": key, "video": vid, "hata": "video bulunamadı"})
            continue
        sn, cur = items[0]["snippet"], items[0].get("localizations") or {}
        new = localized(locs, sn.get("description", "")) if locs else {}
        changed = {lng: v for lng, v in new.items() if cur.get(lng) != v}
        entry = {"anahtar": key, "video": vid, "baslik": sn.get("title", ""), "yerel_ekle": sorted(changed),
                 "altyazi_ekle": [], "snippet": sn, "localizations": {**cur, **new}}
        if changed:
            used += COST_UPDATE
        if captions and srts:
            have = client.get(f"{API}/captions", {"part": "snippet", "videoId": vid}, where="captions.list")
            used += COST_LIST
            existing = {i["snippet"]["language"] for i in have.get("items", [])}
            for lng, path in srts.items():
                if lng in existing:
                    continue
                if used + COST_CAPTION > quota:
                    out["kalan_altyazi"].append(f"{key}:{lng}")
                    continue
                entry["altyazi_ekle"].append([lng, str(path)])
                used += COST_CAPTION
        out["videolar"].append(entry)
    out["kota"] = used
    return out


def apply(client: Client, p: dict, real: bool = False, log=print) -> list[str]:
    done = []
    for e in p["videolar"]:
        if e.get("hata"):
            log(f"{e['anahtar']}: {e['hata']}")
            continue
        sn = e["snippet"]
        if e["yerel_ekle"]:
            body = {"id": e["video"], "snippet": {
                "title": sn["title"], "description": sn.get("description", ""), "tags": sn.get("tags", []),
                "categoryId": sn.get("categoryId", "27"), "defaultLanguage": sn.get("defaultLanguage") or "en"},
                "localizations": e["localizations"]}
            if real:
                client.call("PUT", f"{API}/videos", params={"part": "snippet,localizations"}, json_body=body,
                            where="videos.update")
                done.append(f"{e['anahtar']}: yerel başlık/açıklama {', '.join(e['yerel_ekle'])}")
            log(("" if real else "[deneme] ") + f"{e['baslik']}: yerel başlık/açıklama → {', '.join(e['yerel_ekle'])}")
        for lng, path in e["altyazi_ekle"]:
            if real:
                insert_caption(client, e["video"], Path(path), language=lng, name=LANG_NAMES.get(lng, lng))
                done.append(f"{e['anahtar']}: {lng} altyazısı")
            log(("" if real else "[deneme] ") + f"{e['baslik']}: {lng} altyazısı yüklenir")
    if p.get("kalan_altyazi"):
        log(f"Kota sınırı: {len(p['kalan_altyazi'])} altyazı sonraki güne kaldı ({', '.join(p['kalan_altyazi'])})")
    log(f"Tahmini kota: {p['kota']} birim (günlük 10.000)")
    return done


def ids_from_results(folder: Path) -> dict[str, str]:
    res = folder / "yayin-sonucu.json"
    if not res.is_file():
        return {}
    return {k: v["id"] for k, v in json.loads(res.read_text(encoding="utf-8")).get("videolar", {}).items()
            if v.get("id")}

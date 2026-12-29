"""GEÇİCİ (29.12.2026): iki kanaldaki 53 eski videoyu kalıcı siler. Ekrem 29.12 18:32 TR: "53'ünü de sil".

Kapsam yalnız aşağıdaki kimlikler (29.12 18:20 TR okuması). Her kanalda token'ın kanal kimliği denetlenir.
Kanalda listede olmayan video varsa ona dokunulmaz, bildirilir. Önce planlı 18, sonra kalanlar.
Silmeden önce istatistikler CSV olarak yazdırılır. Varsayılan kuru çalışma; --gercek siler.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import ANALYTICS, API, ApiError, Client, Credentials  # noqa: E402

PLANLI = {
    "ana": ["EwdCbQlxdAU", "8Y0tkpWAszw", "8OozAyY9nBk", "oDK7Caq7o10", "dhXIW0JmX_o", "O9uuIKFkh_8", "HDa1gHRlS2U",
            "W72l9MRVHeQ", "l_ivB1Siu-4"],
    "global": ["sLMbuPs1hQE", "voL0NrNSj5M", "G7TJHF5IQwo", "Y6MaJixYecY", "V_7GCOR6WM0", "unc5f6F4G5M", "qr6i0mjiKII",
               "1jRud3Ypl2E", "f3P3xDomOGs"],
}
KALAN = {
    "ana": ["IpHkXKfqcAc", "WsGSRIEBJVY", "roYz1rw9BBY", "yrg5y4yE5bc", "R7dnssJPUH0", "sPCrLSA6uO8", "y1-oC5QJJC0",
            "O2FtNdfhGnc", "cX5itbSLqT8", "FFLgXHLtjtQ", "y51oNJM8ZTw", "X5P4Rh_I588", "NAzfvmraacQ", "j7phGgWIX38",
            "Kanu7-hyiiI", "vZfLz0ZtTf0", "HAPioYItogY", "cb_HHomfWcc", "NAXCqi3tlI8", "z20gJlpp2rM", "rDlVIgDBvTY",
            "IjL1CLgKfI8", "Fn7yMdDpDUI", "RC2PuAQ8siE", "Kfi2h-4wark"],
    "global": ["BYN_C1xYTxE", "6sP7QqFDaTA", "pL3IKcBmsNU", "SAjifHF3xJ0", "VMYmbVtdiiI", "N3aLWtUKJLE", "UQjuR9cTuHo",
               "OsjTFywrQRc", "URi4KXxZ0vw", "lZL2naAtz00"],
}
KANAL = {"ana": ("UCALpGwmw6sK60wNbsbueB-w", 34), "global": ("UCJdm6l4NSGinC-rs-lfm3tA", 19)}


def channel_ids(c, pl):
    ids, tok = [], None
    while True:
        p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
        if tok:
            p["pageToken"] = tok
        d = c.get(f"{API}/playlistItems", p)
        ids += [i["contentDetails"]["videoId"] for i in d.get("items", [])]
        tok = d.get("nextPageToken")
        if not tok:
            return ids


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gercek", action="store_true")
    a = ap.parse_args()
    for k in KANAL:
        assert len(PLANLI[k]) + len(KALAN[k]) == KANAL[k][1] and len(set(PLANLI[k] + KALAN[k])) == KANAL[k][1]
    clients, rows, sorun = {}, [], []
    for k, (kimlik, n) in KANAL.items():
        c = Client(Credentials.from_env(kanal=k))
        ch = c.get(f"{API}/channels", {"part": "snippet,contentDetails", "mine": "true"})["items"][0]
        if ch["id"] != kimlik:
            print(f"DUR: {k} token'ı {ch['id']} kanalının, beklenen {kimlik}. Hiçbir şey silinmedi.")
            return 2
        clients[k] = c
        on = channel_ids(c, ch["contentDetails"]["relatedPlaylists"]["uploads"])
        liste = set(PLANLI[k] + KALAN[k])
        disari, eksik = sorted(set(on) - liste), sorted(liste - set(on))
        print(f"{k}: {ch['snippet']['title']} ({kimlik}) kanalda {len(on)}, listede {n}, listede olmayan {disari}, "
              f"kanalda bulunmayan {eksik}")
        if disari:
            sorun.append(f"{k}: listede olmayan {disari} (dokunulmayacak)")
        if eksik:
            sorun.append(f"{k}: kanalda bulunmayan {eksik}")
        vids = {}
        ids = sorted(liste)
        for i in range(0, len(ids), 50):
            for v in c.get(f"{API}/videos", {"part": "snippet,statistics,status,contentDetails",
                                             "id": ",".join(ids[i:i + 50])}).get("items", []):
                vids[v["id"]] = v
        ana = {}
        try:
            r = c.get(ANALYTICS, {"ids": "channel==MINE", "startDate": "2026-12-01",
                                  "endDate": dt.date.today().isoformat(), "dimensions": "video",
                                  "metrics": "views,averageViewPercentage,averageViewDuration",
                                  "maxResults": 200, "sort": "-views"})
            for row in r.get("rows", []):
                ana[row[0]] = row[2:]
        except ApiError as err:
            print(f"{k}: Analytics okunamadı ({err}); izlenme yüzdesi boş kalacak")
        for vid in PLANLI[k] + KALAN[k]:
            v = vids.get(vid)
            if not v:
                continue
            s, st = v.get("statistics", {}), v["status"]
            av = ana.get(vid, ["", ""])
            rows.append([ch["snippet"]["title"], kimlik, vid, v["snippet"]["title"], v["contentDetails"].get("duration"),
                         st.get("privacyStatus"), v["snippet"].get("publishedAt"), s.get("viewCount", ""),
                         s.get("likeCount", ""), s.get("commentCount", ""), av[0], av[1]])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["kanal", "kanal_kimlik", "video_id", "baslik", "sure", "durum", "yayin", "izlenme", "begeni", "yorum",
                "ort_izlenme_yuzdesi", "ort_izlenme_sn"])
    w.writerows(rows)
    print("---CSV-BASLA---")
    print(buf.getvalue().strip())
    print("---CSV-BITTI---")
    if [s for s in sorun if "bulunmayan" in s and "dokunulmayacak" not in s] and not a.gercek:
        print("UYARI:", sorun)
    print(f"Kuru çalışma toplamı: {len(rows)} video bulundu (beklenen 53); silme maliyeti {len(rows) * 50} birim")
    if not a.gercek:
        return 0 if len(rows) == 53 and not sorun else 1
    if any("bulunmayan" in s for s in sorun):
        print("Not: listedeki bazı videolar kanalda yok; yalnız bulunanlar silinecek.")
    hata = []
    for grup in (PLANLI, KALAN):
        for k, ids in grup.items():
            c = clients[k]
            for vid in ids:
                try:
                    c.call("DELETE", f"{API}/videos", params={"id": vid}, where="videos.delete")
                    print(f"silindi {k} {vid}")
                except ApiError as err:
                    if err.status == 404:
                        print(f"zaten yok {k} {vid}")
                    else:
                        hata.append(f"{k} {vid}: {err}")
                        print(f"HATA {k} {vid}: {err}")
    print("\nSon durum:")
    for k, (kimlik, n) in KANAL.items():
        c = clients[k]
        ch = c.get(f"{API}/channels", {"part": "snippet,contentDetails", "mine": "true"})["items"][0]
        on = channel_ids(c, ch["contentDetails"]["relatedPlaylists"]["uploads"])
        kalan = set(on) & set(PLANLI[k] + KALAN[k])
        print(f"{k}: {ch['snippet']['title']} kanalda kalan video {len(on)}; silinemeyen listedekiler {sorted(kalan)}; "
              f"listede olmayan {sorted(set(on) - set(PLANLI[k] + KALAN[k]))}")
    print("Hatalar:", hata or "yok")
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())

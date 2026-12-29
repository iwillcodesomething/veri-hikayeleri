"""GEÇİCİ (29.12.2026): iki kanaldaki 18 planlı eski videonun yayın tarihini kaldırır, gizli bırakır.

Ekrem 29.12 18:31 TR "sil komple" (silme kapsamı sorulurken önce geri alınabilir kısım: durdurma).
Silmez. Yalnız aşağıdaki kimlikler; her kanalda token'ın kanal kimliği denetlenir. Varsayılan deneme; --gercek yazar.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, Client, Credentials  # noqa: E402

PLAN = {
    "ana": ("UCALpGwmw6sK60wNbsbueB-w", ["EwdCbQlxdAU", "8Y0tkpWAszw", "8OozAyY9nBk", "oDK7Caq7o10", "dhXIW0JmX_o",
                                         "O9uuIKFkh_8", "HDa1gHRlS2U", "W72l9MRVHeQ", "l_ivB1Siu-4"]),
    "global": ("UCJdm6l4NSGinC-rs-lfm3tA", ["sLMbuPs1hQE", "voL0NrNSj5M", "G7TJHF5IQwo", "Y6MaJixYecY", "V_7GCOR6WM0",
                                            "unc5f6F4G5M", "qr6i0mjiKII", "1jRud3Ypl2E", "f3P3xDomOGs"]),
}
KEEP = ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia")


def read(c, ids):
    d = c.get(f"{API}/videos", {"part": "snippet,status", "id": ",".join(ids)})
    return {v["id"]: v for v in d.get("items", [])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gercek", action="store_true")
    a = ap.parse_args()
    hata = 0
    for kanal, (kimlik, ids) in PLAN.items():
        c = Client(Credentials.from_env(kanal=kanal))
        ch = c.get(f"{API}/channels", {"part": "snippet", "mine": "true"})["items"][0]
        print(f"\n== {kanal}: {ch['snippet']['title']} ({ch['id']})")
        if ch["id"] != kimlik:
            print(f"HATA: token {ch['id']} kanalının, beklenen {kimlik}; bu kanalda hiçbir şey yapılmadı"); hata += 1
            continue
        cur = read(c, ids)
        for vid in ids:
            v = cur.get(vid)
            if not v:
                print(f"- {vid}: bulunamadı, atlandı"); hata += 1; continue
            st = v["status"]
            if st.get("privacyStatus") != "private" or not st.get("publishAt"):
                print(f"- {vid}: zaten tarihsiz ya da yayında ({st.get('privacyStatus')}, {st.get('publishAt')}), dokunulmadı")
                continue
            print(f"- {vid}: {st['publishAt']} → tarih kaldırılacak | {v['snippet']['title'][:55]}")
            if a.gercek:
                body = {"id": vid, "status": {k: st[k] for k in KEEP if k in st}}
                body["status"]["privacyStatus"] = "private"
                c.call("PUT", f"{API}/videos", params={"part": "status"}, json_body=body, where="videos.update")
        print("Yeniden okuma:")
        for vid, v in read(c, ids).items():
            st = v["status"]
            ok = st.get("privacyStatus") == "private" and not st.get("publishAt")
            print(f"| {vid} | {st.get('privacyStatus')} | publishAt {st.get('publishAt') or '-'} | "
                  f"yz beyanı {st.get('containsSyntheticMedia')} | çocuk {st.get('selfDeclaredMadeForKids')} | "
                  f"{'TAMAM' if ok else 'BEKLİYOR'} | {v['snippet']['title'][:50]}")
            if a.gercek and not ok:
                hata += 1
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())

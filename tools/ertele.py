"""Tek seferlik: zamanlı (private + publishAt) Short'ların yalnız yayın saatini değiştirir (25 Aralık 2026).

Başlık, açıklama, etiket, dil ve gizlilik değişmez; yalnız status.publishAt güncellenir.
Varsayılan deneme; --gercek ile yazar. Sonra hepsini yeniden okur.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, Client, Credentials  # noqa: E402
from hat.yayin.paket import ISTANBUL, parse_time  # noqa: E402

PLAN = [  # (video id, beklenen başlık başı, eski TR saati, yeni TR saati)
    ("NAXCqi3tlI8", "In 1963, the average woman", "2026-12-26T02:00", "2027-01-13T02:00"),
    ("O9uuIKFkh_8", "In 1800, life expectancy", "2026-12-27T02:00", "2027-01-15T02:00"),
    ("HDa1gHRlS2U", "Here is every country", "2026-12-28T02:00", "2027-01-17T02:00"),
    ("W72l9MRVHeQ", "In 2022, India passed China", "2026-12-29T02:00", "2027-01-19T02:00"),
    ("l_ivB1Siu-4", "China peaked in 2021", "2026-12-30T02:00", "2027-01-21T02:00"),
]
KONTROL = ["HAPioYItogY", "cb_HHomfWcc"]  # 25 Ara 02:00 ve 14:00
KEEP = ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids")


def z(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def tr(s):
    return parse_time(s.replace("Z", "+00:00")).astimezone(ISTANBUL).strftime("%d.%m.%Y %H:%M") if s else "-"


def read(c, ids):
    d = c.get(f"{API}/videos", {"part": "status,snippet", "id": ",".join(ids)})
    return {v["id"]: v for v in d.get("items", [])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gercek", action="store_true")
    a = ap.parse_args()
    c = Client(Credentials.from_env())
    cur = read(c, [p[0] for p in PLAN])
    hata = 0
    for vid, bas, eski, yeni in PLAN:
        v = cur.get(vid)
        if not v:
            print(f"HATA {vid}: bulunamadı"); hata += 1; continue
        st, title = v["status"], v["snippet"]["title"]
        ok = (title.startswith(bas) and st.get("privacyStatus") == "private" and st.get("publishAt")
              and st["publishAt"].startswith(z(parse_time(eski))[:16]))
        print(f"{vid} \"{title[:50]}\" şimdi {st.get('privacyStatus')} {tr(st.get('publishAt'))} TR → {tr(z(parse_time(yeni)))} TR")
        if not ok:
            print(f"  ATLANDI: beklenen durum değil (başlık/gizlilik/saat tutmuyor)"); hata += 1; continue
        if a.gercek:
            body = {"id": vid, "status": {k: st[k] for k in KEEP if k in st}}
            body["status"].update({"privacyStatus": "private", "publishAt": z(parse_time(yeni)),
                                   "containsSyntheticMedia": False})
            c.call("PUT", f"{API}/videos", params={"part": "status"}, json_body=body, where="videos.update")
            print("  güncellendi")
    print("\nYeniden okuma:")
    for vid, v in read(c, [p[0] for p in PLAN] + KONTROL).items():
        st = v["status"]
        print(f"- {vid} {st.get('privacyStatus')} yayın {tr(st.get('publishAt'))} TR | {v['snippet']['title'][:60]}")
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())

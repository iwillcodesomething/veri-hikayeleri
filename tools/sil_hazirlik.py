"""GEÇİCİ, SİLME HAZIRLIĞI (çalıştırılmadı): verilen kimlikleri kanal ve sayı denetiminden geçirir, kuru çalışma yazar.

Kullanım: --kanal ana|global --kimlik UC... --say N --liste ID1,ID2,...
Bu araç hiçbir şey silmez: yalnız denetler ve neyin silineceğini, kota maliyetini yazar (videos.delete = 50 birim).
Gerçek silme, Ekrem kapsamı söyledikten sonra ayrı bir onaylı adımdır.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, Client, Credentials  # noqa: E402

SILME_BIRIM = 50


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kanal", required=True, choices=["ana", "global"])
    ap.add_argument("--kimlik", required=True)
    ap.add_argument("--say", type=int, required=True)
    ap.add_argument("--liste", required=True)
    a = ap.parse_args()
    ids = [x.strip() for x in a.liste.split(",") if x.strip()]
    if len(ids) != a.say or len(set(ids)) != len(ids):
        print(f"HATA: listede {len(ids)} kimlik ({len(set(ids))} tekil), beklenen {a.say}"); return 1
    c = Client(Credentials.from_env(kanal=a.kanal))
    ch = c.get(f"{API}/channels", {"part": "snippet", "mine": "true"})["items"][0]
    if ch["id"] != a.kimlik:
        print(f"HATA: token {ch['id']} kanalının, beklenen {a.kimlik}"); return 1
    found = {}
    for i in range(0, len(ids), 50):
        for v in c.get(f"{API}/videos", {"part": "snippet,status", "id": ",".join(ids[i:i + 50])}).get("items", []):
            found[v["id"]] = v
    print(f"KURU ÇALIŞMA ({ch['snippet']['title']}, {ch['id']}): {len(found)}/{len(ids)} bulundu; "
          f"silme maliyeti {len(found) * SILME_BIRIM} birim")
    for vid in ids:
        v = found.get(vid)
        if not v or v["snippet"]["channelId"] != a.kimlik:
            print(f"- {vid}: bulunamadı ya da başka kanalın → SİLİNMEZ")
            continue
        print(f"- {vid}: {v['status']['privacyStatus']} | {v['snippet']['title'][:60]} → silinecek (çalıştırılmadı)")
    return 0 if len(found) == len(ids) else 1


if __name__ == "__main__":
    sys.exit(main())

"""GEÇİCİ, salt okunur: kanalın bütün videoları (yükleme listesi tüm sayfalar + search forMine), durum ve publishAt."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, Client, Credentials  # noqa: E402

c = Client(Credentials.from_env())
ch = c.get(f"{API}/channels", {"part": "snippet,statistics,contentDetails", "mine": "true"})["items"][0]
print(f"Kanal: {ch['snippet']['title']} | {ch['id']} | videoCount(istatistik) {ch['statistics'].get('videoCount')}")
pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
ids, tok = [], None
while True:
    p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
    if tok: p["pageToken"] = tok
    d = c.get(f"{API}/playlistItems", p)
    ids += [i["contentDetails"]["videoId"] for i in d.get("items", [])]
    tok = d.get("nextPageToken")
    if not tok: break
sids, tok = [], None
while True:
    p = {"part": "id", "forMine": "true", "type": "video", "maxResults": 50}
    if tok: p["pageToken"] = tok
    d = c.get(f"{API}/search", p)
    sids += [i["id"]["videoId"] for i in d.get("items", [])]
    tok = d.get("nextPageToken")
    if not tok: break
print(f"Yükleme listesi: {len(ids)} | search forMine: {len(sids)} | yalnız listede: {sorted(set(ids)-set(sids))} | yalnız aramada: {sorted(set(sids)-set(ids))}")
allids = list(dict.fromkeys(ids + sids))
rows = []
for i in range(0, len(allids), 50):
    for v in c.get(f"{API}/videos", {"part": "snippet,status", "id": ",".join(allids[i:i+50])}).get("items", []):
        st = v["status"]
        rows.append((st.get("publishAt") or "", v["id"], st["privacyStatus"], v["snippet"].get("publishedAt", ""), v["snippet"]["title"][:60]))
print("| publishAt (UTC) | kimlik | durum | yüklenme/yayın | başlık |")
for r in sorted(rows, key=lambda r: (r[0] == "", r[0], r[3])):
    print(f"| {r[0] or '-'} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |")

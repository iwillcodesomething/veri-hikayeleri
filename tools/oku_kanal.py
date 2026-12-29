"""GEÇİCİ, salt okunur: token hangi kanala bağlı, izinler, son yüklemeler. Sır yazdırmaz."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, SCOPES, Client, Credentials  # noqa: E402

c = Client(Credentials.from_env())
print("Kanal ayarı:", c.creds.kanal)
sc = c.granted_scopes()
for s in SCOPES:
    print("İzin", s.rsplit("/", 1)[-1], ":", "var" if s in sc else "YOK")
ch = c.get(f"{API}/channels", {"part": "snippet,statistics,contentDetails", "mine": "true"})["items"][0]
sn, st = ch["snippet"], ch["statistics"]
print(f"Kanal: {sn['title']} | handle {sn.get('customUrl')} | kimlik {ch['id']} | abone {st.get('subscriberCount')} | video {st.get('videoCount')}")
pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
items = c.get(f"{API}/playlistItems", {"part": "snippet", "playlistId": pl, "maxResults": 50}).get("items", [])
ids = [i["snippet"]["resourceId"]["videoId"] for i in items]
vids = c.get(f"{API}/videos", {"part": "snippet,status", "id": ",".join(ids)}).get("items", []) if ids else []
print("Son yüklemeler (en yeni önce, ilk 8):")
for v in vids[:8]:
    print(f"  {v['id']} {v['status']['privacyStatus']} | {v['snippet']['title'][:70]}")
print("İleri tarihli (private + publishAt):")
for v in sorted((v for v in vids if v["status"].get("publishAt")), key=lambda v: v["status"]["publishAt"]):
    print(f"  {v['status']['publishAt']} UTC | {v['id']} | {v['snippet']['title'][:70]}")

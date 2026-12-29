"""GEÇİCİ, salt okunur: yüklenen videoyu geri oku (kanal, durum, süre, başlık, altyazı, kapak)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, Client, Credentials  # noqa: E402

kanal, vid = sys.argv[1], sys.argv[2]
c = Client(Credentials.from_env(kanal=kanal))
v = c.get(f"{API}/videos", {"part": "snippet,status,contentDetails,processingDetails", "id": vid})["items"][0]
sn, st = v["snippet"], v["status"]
print(f"kanal {sn['channelId']} | durum {st['privacyStatus']} | yükleme {st.get('uploadStatus')} | işlem "
      f"{v.get('processingDetails', {}).get('processingStatus')} | süre {v['contentDetails']['duration']} | "
      f"kategori {sn.get('categoryId')} | dil {sn.get('defaultLanguage')}/{sn.get('defaultAudioLanguage')} | "
      f"çocuk {st.get('selfDeclaredMadeForKids')} | yayın {sn.get('publishedAt')}")
print("başlık:", sn["title"])
print("açıklama:", sn["description"].replace("\n", " / "))
caps = c.get(f"{API}/captions", {"part": "snippet", "videoId": vid}).get("items", [])
print("altyazılar:", [(x["snippet"]["language"], x["snippet"]["name"], x["snippet"].get("trackKind")) for x in caps])
th = sn.get("thumbnails", {})
print("kapak:", {k: th[k]["url"].rsplit("/", 1)[-1] for k in th})

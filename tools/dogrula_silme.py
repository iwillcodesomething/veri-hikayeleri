"""GEÇİCİ, salt okunur: silinen videolar gerçekten yok mu (videos.list), kanalda kaç video kaldı."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, Client, Credentials  # noqa: E402
from tools.sil import KALAN, KANAL, PLANLI, channel_ids  # noqa: E402

for k, (kimlik, n) in KANAL.items():
    c = Client(Credentials.from_env(kanal=k))
    ids = PLANLI[k] + KALAN[k]
    var = []
    for i in range(0, len(ids), 50):
        var += [v["id"] for v in c.get(f"{API}/videos", {"part": "id", "id": ",".join(ids[i:i+50])}).get("items", [])]
    ch = c.get(f"{API}/channels", {"part": "snippet,contentDetails,statistics", "mine": "true"})["items"][0]
    on = channel_ids(c, ch["contentDetails"]["relatedPlaylists"]["uploads"])
    print(f"{k}: {ch['snippet']['title']} ({ch['id']}) videos.list ile hâlâ var: {var} | yükleme listesinde {len(on)}: {on} | "
          f"istatistik videoCount {ch['statistics'].get('videoCount')}")

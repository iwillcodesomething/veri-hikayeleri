"""Salt okunur kanal incelemesi (2026-12-24): kanal/video durumu, günlük seri, trafik kaynağı.

Yalnız okuma çağrıları: channels/playlistItems/videos.list ve youtubeAnalytics reports.query.
Kullanım: python3 tools/inceleme.py --cikti <klasör>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import ANALYTICS, API, ApiError, Client, Credentials  # noqa: E402


def q(c, start, end, metrics, dims=None, filters=None, sort=None, maxr=None):
    p = {"ids": "channel==MINE", "startDate": start, "endDate": end, "metrics": metrics}
    if dims:
        p["dimensions"] = dims
    if filters:
        p["filters"] = filters
    if sort:
        p["sort"] = sort
    if maxr:
        p["maxResults"] = maxr
    try:
        r = c.get(ANALYTICS, p, where="reports.query")
    except ApiError as e:
        return {"hata": str(e)[:300]}
    names = [h["name"] for h in r.get("columnHeaders", [])]
    return [dict(zip(names, row)) for row in r.get("rows", []) or []]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--baslangic", default="2026-12-15")
    ap.add_argument("--ad", default=dt.date.today().isoformat())
    a = ap.parse_args()
    c = Client(Credentials.from_env())
    today = dt.date.today().isoformat()
    out = {"olusturma_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    ch = c.get(f"{API}/channels", {"part": "snippet,statistics,status,contentDetails", "mine": "true"})["items"][0]
    out["kanal"] = {"ad": ch["snippet"]["title"], "istatistik": ch.get("statistics"), "durum": ch.get("status")}
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token = [], None
    while True:
        p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
        if token:
            p["pageToken"] = token
        d = c.get(f"{API}/playlistItems", p)
        ids += [i["contentDetails"]["videoId"] for i in d.get("items", [])]
        token = d.get("nextPageToken")
        if not token or len(ids) >= 150:
            break
    vids = []
    for k in range(0, len(ids), 50):
        d = c.get(f"{API}/videos", {"part": "snippet,status,statistics,contentDetails,processingDetails",
                                    "id": ",".join(ids[k:k + 50])})
        for v in d.get("items", []):
            vids.append({"id": v["id"], "baslik": v["snippet"]["title"],
                         "yayin": v["snippet"].get("publishedAt"), "durum": v.get("status"),
                         "istatistik": v.get("statistics"),
                         "sure": v["contentDetails"].get("duration"),
                         "bolge_kisiti": v["contentDetails"].get("regionRestriction"),
                         "yas_kisiti": v["contentDetails"].get("contentRating"),
                         "isleme": v.get("processingDetails", {}).get("processingStatus")})
    out["videolar"] = vids
    s = a.baslangic
    out["gunluk_kanal"] = q(c, s, today, "views,estimatedMinutesWatched,likes,comments,subscribersGained,subscribersLost",
                            "day", sort="day")
    out["gunluk_tur"] = q(c, s, today, "views", "day,creatorContentType", sort="day")
    out["trafik_kanal"] = q(c, s, today, "views,estimatedMinutesWatched", "insightTrafficSourceType", sort="-views")
    out["video_ozet"] = q(c, s, today, "views,averageViewPercentage,averageViewDuration,likes,comments,subscribersGained",
                          "video", sort="-views", maxr=200)
    out["engaged_deneme"] = q(c, s, today, "engagedViews", "day", sort="day")
    out["video_engaged"] = q(c, s, today, "views,engagedViews", "video", sort="-views", maxr=200)
    pub = [v for v in vids if (v["durum"] or {}).get("privacyStatus") == "public"]
    out["video_gunluk"], out["video_trafik"] = {}, {}
    for v in pub:
        out["video_gunluk"][v["id"]] = q(c, s, today, "views,averageViewPercentage", "day", f"video=={v['id']}", "day")
        out["video_trafik"][v["id"]] = q(c, s, today, "views", "insightTrafficSourceType", f"video=={v['id']}", "-views")
    # 2026-12-27: tutma eğrisi, günlük engaged, ülke, abone durumu, cihaz (yalnız okuma)
    out["video_egri"], out["video_gunluk_engaged"], out["video_ulke"] = {}, {}, {}
    for v in pub:
        f = f"video=={v['id']}"
        out["video_egri"][v["id"]] = q(c, s, today, "audienceWatchRatio,relativeRetentionPerformance",
                                       "elapsedVideoTimeRatio", f)
        out["video_gunluk_engaged"][v["id"]] = q(c, s, today, "views,engagedViews,averageViewDuration", "day", f, "day")
        out["video_ulke"][v["id"]] = q(c, s, today, "views", "country", f, "-views", 15)
    out["ulke"] = q(c, s, today, "views,engagedViews,averageViewPercentage", "country", sort="-views", maxr=30)
    out["abone_durumu"] = q(c, s, today, "views", "subscribedStatus")
    out["cihaz"] = q(c, s, today, "views", "deviceType")
    out["arama_terimleri"] = q(c, s, today, "views", "insightTrafficSourceDetail",
                               "insightTrafficSourceType==YT_SEARCH", "-views", 25)
    days = [r for r in out["gunluk_kanal"] if isinstance(out["gunluk_kanal"], list) and r.get("views")]
    out["analytics_son_veri_gunu"] = days[-1]["day"] if days else None
    o = Path(a.cikti)
    o.mkdir(parents=True, exist_ok=True)
    (o / f"inceleme-{a.ad}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("analytics son veri günü:", out["analytics_son_veri_gunu"], "video:", len(vids), "açık:", len(pub))
    return 0


if __name__ == "__main__":
    sys.exit(main())

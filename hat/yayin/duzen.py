"""V4: kanal düzeni. Oynatma listeleri, Short → uzun video bağlantıları, sabit yorum ve bitiş ekranı/kart taslakları.

Okuma (her zaman): channels/playlistItems/videos.list, playlists.list ve her listenin playlistItems.list'i.
Yazma (yalnız `--gercek`): playlists.insert (eksik aile listesi) ve playlistItems.insert (listede olmayan uzun video).
Bitiş ekranı, kartlar ve yorum sabitleme API'de yok: bunlar için Studio adımı ve hazır metin yazılır.
Varsayılan deneme: hiçbir istek kanala yazmaz.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .google import API
from .rapor import SHORT_MAX_SEC, channel_videos, iso_duration

PLAYLISTS = {
    "money": ("Money, by the numbers", "Prices, incomes and wealth across countries and decades, told with open data."),
    "health": ("Health and life, in data", "How long and how well people live, and what the numbers say about why."),
    "work": ("Work and jobs, in data", "Hours, pay and jobs around the world, from open datasets."),
    "tech": ("Technology, in data", "How phones, the internet and new tools spread, curve by curve."),
    "energy": ("The energy transition, in data", "Solar, wind, coal and nuclear: who makes power and how it is changing."),
    "population": ("People and population, in data", "Births, cities and ageing: how humanity is changing shape."),
    "other": ("More data stories", "Data stories that do not fit one shelf."),
}
MARKER = "[curvelore:"   # liste açıklamasının sonuna aile işareti: başlık değişse de liste tanınır
LINK_RE = re.compile(r"(youtu\.be/|youtube\.com/(?:watch\?v=|shorts/))([A-Za-z0-9_-]{11})")


@dataclass
class Video:
    id: str
    title: str
    kind: str
    description: str
    privacy: str
    family: str | None = None
    project: str | None = None


@dataclass
class Plan:
    create: list[dict] = field(default_factory=list)      # {"family", "title", "description"}
    add: list[dict] = field(default_factory=list)         # {"family", "playlist_id"|None, "video_id", "title"}
    short_links: list[dict] = field(default_factory=list)  # Short açıklamasında uzun video bağlantısı yok
    unknown: list[str] = field(default_factory=list)       # ailesi bulunamayan uzun videolar


def _norm(t: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"#\w+", "", t.lower())))


def families_from_registry(registry: list[dict]) -> dict[str, str]:
    return {_norm(e["title"]): e.get("family", "other") for e in registry if e.get("title")}


def _registry_entry(title: str, registry: list[dict]) -> dict | None:
    """Başlıkla kayıt satırı; Studio'da başlık sonradan değiştiyse en benzer satır (≥ 0,6)."""
    import difflib
    key = _norm(title)
    best, score = None, 0.0
    for e in registry:
        if not e.get("title"):
            continue
        r = 1.0 if _norm(e["title"]) == key else difflib.SequenceMatcher(None, _norm(e["title"]), key).ratio()
        if r > score:
            best, score = e, r
    return best if score >= 0.6 else None


def read_channel(client, registry: list[dict]) -> tuple[list[Video], list[dict]]:
    _, vids = channel_videos(client)
    out = []
    for v in vids:
        dur = iso_duration(v["contentDetails"].get("duration", ""))
        e = _registry_entry(v["snippet"]["title"], registry) or {}
        out.append(Video(v["id"], v["snippet"]["title"], "short" if 0 < dur <= SHORT_MAX_SEC else "long",
                         v["snippet"].get("description", ""), v.get("status", {}).get("privacyStatus", ""),
                         e.get("family"), e.get("project")))
    pls = client.get(f"{API}/playlists", {"part": "snippet,contentDetails", "mine": "true", "maxResults": 50},
                     where="playlists.list").get("items", [])
    lists = []
    for p in pls:
        items = client.get(f"{API}/playlistItems", {"part": "contentDetails", "playlistId": p["id"],
                                                    "maxResults": 50}, where="playlistItems.list").get("items", [])
        lists.append({"id": p["id"], "title": p["snippet"]["title"], "description": p["snippet"].get("description", ""),
                      "videos": [i["contentDetails"]["videoId"] for i in items]})
    return out, lists


def _family_of_list(pl: dict) -> str | None:
    m = re.search(re.escape(MARKER) + r"(\w+)\]", pl.get("description", ""))
    if m:
        return m.group(1)
    for fam, (title, _) in PLAYLISTS.items():
        if _norm(pl["title"]) == _norm(title):
            return fam
    return None


def make_plan(videos: list[Video], lists: list[dict]) -> Plan:
    plan = Plan()
    by_family = {}
    for pl in lists:
        fam = _family_of_list(pl)
        if fam:
            by_family.setdefault(fam, pl)
    longs = [v for v in videos if v.kind == "long" and v.privacy in ("public", "private", "unlisted")]
    for v in longs:
        if not v.family:
            plan.unknown.append(v.title)
            continue
        pl = by_family.get(v.family)
        if pl is None and not any(c["family"] == v.family for c in plan.create):
            title, desc = PLAYLISTS.get(v.family, PLAYLISTS["other"])
            plan.create.append({"family": v.family, "title": title, "description": f"{desc}\n\n{MARKER}{v.family}]"})
        if pl is None or v.id not in pl["videos"]:
            plan.add.append({"family": v.family, "playlist_id": pl["id"] if pl else None, "video_id": v.id,
                             "title": v.title})
    long_ids = {v.id for v in longs}
    for v in videos:
        if v.kind != "short":
            continue
        linked = {m.group(2) for m in LINK_RE.finditer(v.description)}
        if not linked & long_ids:
            # önce aynı projenin uzun videosu, yoksa aynı ailedeki; ikisi de yoksa öneri yok (yanlış bağlantı verme)
            own = [x for x in longs if x.project and x.project == v.project]
            same = [x for x in longs if x.family and x.family == v.family]
            pick = own or same
            plan.short_links.append({"video_id": v.id, "title": v.title, "oneri": pick[0].id if pick else None,
                                     "neden": "aynı proje" if own else ("aynı aile" if same else None)})
    return plan


def pinned_comment(take: str, question: str, sources_hint: str = "Sources and method are in the description.") -> str:
    """Sabit yorum taslağı: kendi yorumumuz + izleyiciye bir soru (etkileşim) + kaynak notu. Tavsiye vermez."""
    take = " ".join(take.split())
    return f"Our take: {take}\n\n{question.strip()}\n\n{sources_hint}"


def comment_question(family: str | None) -> str:
    return {
        "money": "Which country's number surprised you most? Tell us where you are watching from.",
        "health": "Did any country's number surprise you? Which one should we look at next?",
        "work": "How many hours a week do people work where you live? We may use the answers in a follow-up.",
        "tech": "When did you first get online or get a phone? Year and country in the replies.",
        "energy": "How is electricity made where you live? Name the country and we will check the data.",
        "population": "Is your country growing or shrinking? Guess first, then check the chart.",
    }.get(family or "", "What should we chart next? The most requested topic goes on our list.")


END_SCREEN = """## {title}

- Bitiş ekranı (son ≥ 8 sn): Studio → Düzenleyici → Bitiş ekranı → "Video: izleyiciye en uygun" + "Abone ol".
  İkinci video öğesi olarak aynı ailedeki liste: **{playlist}**.
- Kart: açık döngünün cevaplandığı bölümden hemen sonra, aynı ailedeki listeye ya da en çok izlenen uzun videoya.
- Sabit yorum (Studio → Yorumlar → yorumu yaz → ⋮ → Sabitle):

```
{comment}
```
"""


def render_markdown(plan: Plan, videos: list[Video], comments: dict[str, str]) -> str:
    lines = ["# Kanal düzeni planı", "", "Deneme çıktısı: aşağıdakilerin hiçbiri kanala yazılmadı.", "",
             "## Oynatma listeleri", ""]
    if not plan.create and not plan.add:
        lines.append("- Değişiklik yok: her uzun video ailesinin listesinde.")
    for c in plan.create:
        lines.append(f"- Yeni liste: **{c['title']}** ({c['family']})")
    for a in plan.add:
        lines.append(f"- Listeye ekle: \"{a['title']}\" → {PLAYLISTS.get(a['family'], PLAYLISTS['other'])[0]}")
    for u in plan.unknown:
        lines.append(f"- Ailesi bilinmiyor (özgünlük kaydında yok): \"{u}\"; elle seç.")
    lines += ["", "## Short → uzun video bağlantıları", ""]
    if not plan.short_links:
        lines.append("- Her Short açıklamasında bir uzun video bağlantısı var.")
    for s in plan.short_links:
        if not s["oneri"]:
            lines.append(f"- \"{s['title']}\": açıklamada uzun video bağlantısı yok; eşleşen uzun video bulunamadı, "
                         "elle seç.")
            continue
        lines.append(f"- \"{s['title']}\": açıklamada uzun video bağlantısı yok. Önerilen satır ({s['neden']}): "
                     f"`Full story: https://youtu.be/{s['oneri']}` (Studio'da açıklamaya ve \"İlgili video\" alanına).")
    lines += ["", "## Bitiş ekranı, kartlar ve sabit yorum (Studio, elle)", ""]
    for v in videos:
        if v.kind != "long":
            continue
        lines.append(END_SCREEN.format(title=v.title, playlist=PLAYLISTS.get(v.family or "other", PLAYLISTS["other"])[0],
                                       comment=comments.get(v.id) or pinned_comment(
                                           "the numbers in this video come from open data; see the description.",
                                           comment_question(v.family))))
    return "\n".join(lines) + "\n"


def apply(client, plan: Plan, log=print) -> dict:
    """Yalnız `--gercek` ile çağrılır: eksik listeleri kurar, videoları ekler. Tekrar çalıştırmak güvenli (plan
    her seferinde kanalın güncel durumundan çıkarılır)."""
    made = {}
    for c in plan.create:
        r = client.call("POST", f"{API}/playlists", params={"part": "snippet,status"},
                        json_body={"snippet": {"title": c["title"], "description": c["description"],
                                               "defaultLanguage": "en"}, "status": {"privacyStatus": "public"}},
                        where="playlists.insert").json()
        made[c["family"]] = r["id"]
        log(f"Liste kuruldu: {c['title']} ({r['id']})")
    added = []
    for a in plan.add:
        pid = a["playlist_id"] or made.get(a["family"])
        if not pid:
            continue
        client.call("POST", f"{API}/playlistItems", params={"part": "snippet"},
                    json_body={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video",
                                                                             "videoId": a["video_id"]}}},
                    where="playlistItems.insert")
        added.append(a["video_id"])
        log(f"Eklendi: {a['title']}")
    return {"listeler": made, "eklenen": added}


def comments_from_packages(folders: list[Path], videos: list[Video]) -> dict[str, str]:
    """Paket metnindeki "Our take:" satırından sabit yorum (başlıkla eşlenir)."""
    from .paket import TEXT_SUFFIX, parse_upload_text
    by_title = {_norm(v.title): v for v in videos}
    out = {}
    for f in folders:
        for txt in Path(f).glob("*" + TEXT_SUFFIX):
            meta = parse_upload_text(txt.read_text(encoding="utf-8"))
            v = by_title.get(_norm(meta["title"]))
            m = re.search(r"Our take:\s*(.+)", meta["description"])
            if v and m:
                out[v.id] = pinned_comment(m.group(1), comment_question(v.family))
    return out


def run(client, registry: list[dict], out: Path, packages: list[Path] | None = None, real: bool = False) -> int:
    videos, lists = read_channel(client, registry)
    plan = make_plan(videos, lists)
    md = render_markdown(plan, videos, comments_from_packages(packages or [], videos))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "kanal-duzeni.md").write_text(md, encoding="utf-8")
    (out / "kanal-duzeni.json").write_text(json.dumps(plan.__dict__, ensure_ascii=False, indent=1) + "\n",
                                           encoding="utf-8")
    print(md)
    if real:
        print(json.dumps(apply(client, plan), ensure_ascii=False))
    else:
        print("Deneme bitti; oynatma listelerini kurmak için --gercek (yalnız Ekrem'in onayıyla).")
    return 0

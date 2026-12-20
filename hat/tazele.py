"""V8: yayımlanmış videoları tazeleme önerileri.

Akış: `python -m hat veri --zorla` (veri kesitleri kaynaktan yenilenir, değişen dosya uyarılır) → `python -m hat tazele`.
Tazele her projenin senaryodaki rakamlarını (claims) **güncel kesitlerle** yeniden hesaplar ve tutmayan her rakam için
açıklama güncellemesi + sabit yorum taslağı yazar. Ayrıca her veri setinin yaşını (manifest) ve radar durumuna göre
kaynak deponun değişip değişmediğini söyler. Videoya dokunmaz; güncellemeyi uygulamak `python -m hat tazele-uygula`
(yayin/cli, varsayılan deneme) ile ve yalnız Ekrem'in onayıyla olur.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import config
from .factcheck import _decimals, check_claim

UPDATE_TAG = "Data update"


def _fmt_like(value: float, shown: str) -> str:
    dec = _decimals(shown)
    return f"{value:,.{dec}f}" if "," in shown else f"{value:.{dec}f}"


def stale_claims(project) -> list[dict]:
    out = []
    claims = project.claims
    for cid, c in claims.items():
        if c.get("kind") in ("assert", "missing", "monotonic"):
            r = check_claim(cid, c, claims)
            if not r.ok:
                out.append({"iddia": cid, "tur": "ifade", "gosterilen": c.get("says", c.get("expr", "")),
                            "yeni": None, "not": r.note})
            continue
        r = check_claim(cid, c, claims)
        if r.ok:
            continue
        new = None if r.actual is None else _fmt_like(r.actual / float(c.get("scale", 1)), str(c["shown"]))
        out.append({"iddia": cid, "tur": "rakam", "gosterilen": str(c["shown"]), "yeni": new, "not": r.note,
                    "veri": r.source})
    return out


def dataset_age(today: dt.date) -> dict[str, int]:
    from .data import load_manifest
    ages = {}
    for f in load_manifest()["files"].values():
        d = dt.date.fromisoformat(f["fetched_at"][:10])
        ages[f["dataset"]] = min(ages.get(f["dataset"], 10 ** 6), (today - d).days)
    return ages


def update_note(project, stale: list[dict], today: dt.date) -> str:
    nums = [s for s in stale if s["tur"] == "rakam" and s["yeni"]]
    parts = [f"{s['gosterilen']} → {s['yeni']}" for s in nums[:4]]
    src = sorted({s.get("veri", "") for s in nums if s.get("veri")})
    head = f"{UPDATE_TAG} ({today.isoformat()}): the source data has been revised since this video was made."
    body = (" Updated figures: " + "; ".join(parts) + ".") if parts else ""
    tail = f" Source: {', '.join(src)}." if src else ""
    return head + body + tail + " The video shows the figures as they were when it was published."


def build(projects: list | None = None, today: dt.date | None = None, registry: list[dict] | None = None) -> dict:
    from .ozgunluk import load_registry
    from .script import load_project
    today = today or dt.date.today()
    registry = load_registry() if registry is None else registry
    published = {e["project"] for e in registry}
    if projects is None:
        projects = [load_project(p.parent) for p in sorted(config.PROJECTS_DIR.glob("*/script.yaml"))]
    rows = []
    for p in projects:
        st = stale_claims(p)
        titles = [x.title for x in p.pieces() if x.title]
        rows.append({"proje": p.id, "yayinda": p.id in published, "basliklar": titles, "veri": list(p.datasets),
                     "eskiyen": st, "not": update_note(p, st, today) if st else None})
    return {"tarih": today.isoformat(), "projeler": rows, "veri_yasi": dataset_age(today)}


def render_markdown(data: dict) -> str:
    lines = [f"# Tazeleme raporu ({data['tarih']})", "",
             "Rakamlar güncel veri kesitleriyle yeniden hesaplandı (önce `python -m hat veri --zorla`). "
             "Videolara dokunulmadı.", "", "## Veri setlerinin yaşı", ""]
    lines += [f"- {k}: {v} gün önce indirildi" + (" (30 günden eski: `python -m hat veri --zorla`)" if v > 30 else "")
              for k, v in sorted(data["veri_yasi"].items())]
    lines += ["", "## Projeler", ""]
    for r in data["projeler"]:
        state = "yayında" if r["yayinda"] else "kayıtta yok"
        if not r["eskiyen"]:
            lines.append(f"- ✅ **{r['proje']}** ({state}): bütün rakamlar güncel veriyle tutuyor.")
            continue
        lines.append(f"- ⚠️ **{r['proje']}** ({state}): {len(r['eskiyen'])} rakam değişti.")
        for s in r["eskiyen"]:
            if s["tur"] == "rakam":
                lines.append(f"  - {s['iddia']}: videoda {s['gosterilen']}, güncel veride {s['yeni'] or '?'}")
            else:
                lines.append(f"  - {s['iddia']}: artık doğru değil: \"{s['gosterilen']}\"")
        lines += ["", "  Açıklamanın başına eklenecek satır (ve aynı metin sabit yorum olarak):", "", "  ```",
                  f"  {r['not']}", "  ```", ""]
    return "\n".join(lines) + "\n"


def calistir() -> int:
    data = build()
    out = config.BUILD_DIR / "tazele.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(data), encoding="utf-8")
    (config.BUILD_DIR / "tazele.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                                                 encoding="utf-8")
    print(out.read_text(encoding="utf-8"))
    print("Yazıldı:", out)
    return 0


# ------------------------------------------------------------------ uygulama (yayin/cli, varsayılan deneme)

def plan_updates(data: dict, videos: list[dict]) -> list[dict]:
    """tazele.json + kanal videoları → hangi videonun açıklamasının başına hangi satır eklenecek."""
    import re

    def norm(t):
        return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"#\w+", "", t.lower())))
    by_title = {norm(v["snippet"]["title"]): v for v in videos}
    plan = []
    for r in data["projeler"]:
        if not r.get("not"):
            continue
        for t in r["basliklar"]:
            v = by_title.get(norm(t))
            if not v:
                continue
            desc = v["snippet"].get("description", "")
            if desc.startswith(UPDATE_TAG) and r["not"] in desc:
                continue                     # aynı güncelleme zaten var
            plan.append({"video": v["id"], "baslik": v["snippet"]["title"], "satir": r["not"],
                         "snippet": v["snippet"]})
    return plan


def apply_updates(client, plan: list[dict], real: bool = False, log=print) -> list[str]:
    from .yayin.google import API
    from .yayin.paket import DESCRIPTION_MAX
    done = []
    for p in plan:
        sn = p["snippet"]
        desc = f"{p['satir']}\n\n{sn.get('description', '')}"[:DESCRIPTION_MAX]
        body = {"id": p["video"], "snippet": {"title": sn["title"], "description": desc,
                                              "categoryId": sn.get("categoryId", "27"), "tags": sn.get("tags", []),
                                              "defaultLanguage": sn.get("defaultLanguage", "en")}}
        if not real:
            log(f"[deneme] {p['baslik']}: açıklamanın başına → {p['satir'][:120]}…")
            continue
        client.call("PUT", f"{API}/videos", params={"part": "snippet"}, json_body=body, where="videos.update")
        done.append(p["video"])
        log(f"Güncellendi: {p['baslik']}")
    return done

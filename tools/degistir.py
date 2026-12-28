"""Tek seferlik (28 Aralık 2026): 4 Short'un yeni açılışlı kopyasını yayına hazırlar, eskisini siler.

Ekrem 28.12.2026 17:40 TR: "Altısını değiştir". Yalnız aşağıdaki dört eski kimlik silinebilir; liste dışında
hiçbir video silinmez. Bu araç geçici daldadır, main'e birleştirilmez.

Her çift için sıra:
1. Yeni kopya kuyrukta bitmiş olmalı (video + en/es/pt altyazı + kapak), kimliği kuyruk.json'dan okunur.
2. YouTube'dan okunur: yeni kopya gizli, işlenmiş, başlığı eskisiyle aynı, İngilizce altyazısı var;
   eski kopya hâlâ gizli, yayın saati planlanan saat ve en az 30 dk ileride.
3. --gercek: yeniye eskisinin yayın saati verilir, yeniden okunup doğrulanır; sonra eski silinir ve
   yokluğu doğrulanır. Silme başarısız olursa yeninin saati geri alınır (ikisi birden yayına çıkmasın).
Varsayılan deneme: hiçbir şey yazılmaz.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.google import API, ApiError, Client, Credentials  # noqa: E402

DAL = "paket/2026-12-26-money-1800-shortlar"
PLAN = [  # (eski kimlik, yeni anahtar, beklenen başlık başı, yayın saati UTC)
    ("8Y0tkpWAszw", "short-1-china-cities-yeni", "China's cities gained 738 million", "2026-12-30T23:00:00Z"),
    ("8OozAyY9nBk", "short-2-korea-ghana-yeni", "1960: Ghana was richer than South Korea", "2026-12-31T11:00:00Z"),
    ("oDK7Caq7o10", "short-2-denmark-wind-yeni", "Denmark gets 58% of its electricity", "2026-12-31T23:00:00Z"),
    ("dhXIW0JmX_o", "short-2-india-countryside-yeni", "India's countryside alone has 938 million", "2027-01-01T11:00:00Z"),
]
SILINEBILIR = {p[0] for p in PLAN}
KEEP = ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids")
PAY = dt.timedelta(minutes=30)


def tr(s: str | None) -> str:
    if not s:
        return "-"
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")) + dt.timedelta(hours=3)
    return t.strftime("%d.%m %H:%M") + " TR"


def read(c: Client, ids: list[str]) -> dict:
    d = c.get(f"{API}/videos", {"part": "snippet,status,processingDetails", "id": ",".join(ids)})
    return {v["id"]: v for v in d.get("items", [])}


def has_en_caption(c: Client, vid: str) -> bool:
    d = c.get(f"{API}/captions", {"part": "snippet", "videoId": vid})
    return any(i["snippet"].get("language") == "en" for i in d.get("items", []))


def set_publish(c: Client, vid: str, st: dict, when: str | None) -> None:
    body = {"id": vid, "status": {k: st[k] for k in KEEP if k in st}}
    body["status"]["privacyStatus"] = "private"
    body["status"]["containsSyntheticMedia"] = bool(st.get("containsSyntheticMedia", False))
    if when:
        body["status"]["publishAt"] = when
    c.call("PUT", f"{API}/videos", params={"part": "status"}, json_body=body, where="videos.update")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuyruk", required=True)
    ap.add_argument("--gercek", action="store_true")
    a = ap.parse_args()
    q = json.loads(Path(a.kuyruk).read_text(encoding="utf-8"))
    yeni = {e["anahtar"]: e for e in q["ogeler"] if e["dal"] == DAL}
    c = Client(Credentials.from_env())
    now = dt.datetime.now(dt.timezone.utc)
    hazir, sonuc, hata = [], [], 0
    for old, key, bas, when in PLAN:
        e = yeni.get(key)
        if not e or e.get("durum") != "tamam" or not e.get("video_id"):
            print(f"{key}: yeni kopya kuyrukta henüz bitmedi ({e.get('durum') if e else 'kayıt yok'}); eski {old} kaldı")
            continue
        hazir.append((old, e["video_id"], bas, when))
    if not hazir:
        print("Hazır çift yok.")
        return 0
    cur = read(c, [x for h in hazir for x in h[:2]])
    for old, new, bas, when in hazir:
        o, n = cur.get(old), cur.get(new)
        print(f"\n{bas[:40]}…  eski {old} → yeni {new}, yayın {tr(when)}")
        if not n:
            print("  ATLANDI: yeni kopya YouTube'da bulunamadı"); hata += 1; continue
        if not o:
            print("  Eski kopya YouTube'da yok (daha önce silinmiş olabilir).")
        ns, nsn = n["status"], n["snippet"]
        sorun = []
        if not nsn["title"].startswith(bas):
            sorun.append("yeni başlık beklenen değil")
        if ns.get("privacyStatus") != "private":
            sorun.append(f"yeni gizli değil ({ns.get('privacyStatus')})")
        if n.get("processingDetails", {}).get("processingStatus") != "succeeded":
            sorun.append("yeni işlenmemiş")
        if ns.get("publishAt") and ns["publishAt"] != when:
            sorun.append(f"yeninin saati farklı ({tr(ns['publishAt'])})")
        if not has_en_caption(c, new):
            sorun.append("yenide İngilizce altyazı yok")
        if o:
            os_, osn = o["status"], o["snippet"]
            if old not in SILINEBILIR:
                sorun.append("eski kimlik listede değil")
            if osn["title"] != nsn["title"]:
                sorun.append("eski ve yeni başlık aynı değil")
            if os_.get("privacyStatus") != "private" or os_.get("publishAt") != when:
                sorun.append(f"eski artık planlanan durumda değil ({os_.get('privacyStatus')}, {tr(os_.get('publishAt'))})")
        # 30 dk payı YouTube'daki yayın saatinden: eski kopyanın publishAt'ı (yoksa planlanan saat).
        yt = (o or {}).get("status", {}).get("publishAt") or when
        if min(dt.datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (yt, when)) < now + PAY:
            sorun.append(f"yayın saatine 30 dakikadan az kaldı (YouTube'daki saat {tr(yt)})")
        if sorun:
            print("  ATLANDI: " + "; ".join(sorun)); hata += 1; continue
        print("  denetim tamam: yeni gizli, işlenmiş, aynı başlık, İngilizce altyazı var; eski hâlâ yayınlanmamış")
        if not a.gercek:
            print("  (deneme: değişiklik yapılmadı)"); continue
        if ns.get("publishAt") != when:
            set_publish(c, new, ns, when)
        chk = read(c, [new]).get(new, {}).get("status", {})
        if chk.get("publishAt") != when or chk.get("privacyStatus") != "private":
            print(f"  HATA: yeninin saati doğrulanamadı ({chk.get('privacyStatus')}, {tr(chk.get('publishAt'))}); eski silinmedi")
            hata += 1; continue
        print(f"  yeni kopyaya yayın saati verildi: {tr(chk['publishAt'])}")
        if o:
            try:
                c.call("DELETE", f"{API}/videos", params={"id": old}, where="videos.delete")
            except ApiError as err:
                print(f"  HATA: eski silinemedi ({err}); yeninin saati geri alınıyor")
                set_publish(c, new, chk, None)
                hata += 1; continue
            if read(c, [old]):
                print("  HATA: eski hâlâ görünüyor; yeninin saati geri alınıyor")
                set_publish(c, new, chk, None)
                hata += 1; continue
            print(f"  eski {old} silindi (YouTube'dan okundu, yok)")
        sonuc.append((old, new, when))
    print("\nÖzet:")
    for old, new, when in sonuc:
        print(f"- {new} yayın {tr(when)} (eski {old} silindi)")
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())

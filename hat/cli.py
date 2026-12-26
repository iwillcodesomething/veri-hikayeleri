"""Command line: python -m hat <komut>."""
from __future__ import annotations

import argparse
import sys

from . import config


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="hat", description="Veri hikâyeleri üretim hattı")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("veri", help="açık verileri indir, manifest ve kesitleri güncelle")
    p.add_argument("datasets", nargs="*")
    p.add_argument("--zorla", action="store_true")
    sub.add_parser("model", help="Kokoro ses modelini indir")
    p = sub.add_parser("dogrula", help="senaryodaki rakamları veriyle karşılaştır")
    p.add_argument("proje")
    p = sub.add_parser("uret", help="videoları, küçük resimleri ve yayın paketini üret")
    p.add_argument("proje")
    p.add_argument("--yalniz", choices=["long", "shorts"], default=None)
    p.add_argument("--taslak", action="store_true", help="düşük çözünürlüklü hızlı önizleme")
    p = sub.add_parser("kalite", help="kalite kapısını çalıştır")
    p.add_argument("proje")
    sub.add_parser("kimlik", help="kanal adı / logo / kapak önerilerini üret")
    p = sub.add_parser("ozgunluk", help="Format V3: senaryoyu önceki videolarla karşılaştır (render öncesi)")
    p.add_argument("proje")
    p = sub.add_parser("ozgunluk-kaydet", help="bir projenin videolarını özgünlük kaydına ekle (küçük resimlerle)")
    p.add_argument("proje")
    p.add_argument("--kucuk-resim", action="append", default=[], metavar="PARCA=DOSYA",
                   help="ör. v2-korea=/yol/kapak.png; verilmezse build/<id>/ altındaki dosyalar aranır")
    p = sub.add_parser("viral", help="viral-ortak + mizah-duygu becerileriyle başlık/açıklama/etiket ve anlatım kontrolü (danışma)")
    p.add_argument("proje")
    p.add_argument("--rapor", help="haftalık raporlar klasörü: önceki Short'ların açılışı ve kalma oranı için")
    p = sub.add_parser("varyant", help="V2: uzun video için 3 başlık + 3 küçük resim (Studio Test & Compare)")
    p.add_argument("proje")
    p = sub.add_parser("radar", help="V3: konu radarı (yayın takvimi, veri deposu değişikliği, aile ağırlığı)")
    p.add_argument("--tarih", help="bu tarihe göre (YYYY-MM-DD); varsayılan bugün")
    p.add_argument("--cevrimdisi", action="store_true", help="veri depolarına bakma")
    p.add_argument("--kaydetme", action="store_true", help="data/radar-durum.json'u güncelleme")
    p.add_argument("--rapor", help="V21: haftalık rapor JSON'u ya da klasörü (aile performansı; varsayılan build/raporlar)")
    p = sub.add_parser("ceviri", help="V5: çeviri rakam kapısı + çeviri altyazıları + yerelleştirilmiş başlık/açıklama")
    p.add_argument("proje")
    p.add_argument("--dizin", help="paket klasörü (İngilizce SRT'lerin olduğu yer); varsayılan build/<id>/")
    p = sub.add_parser("dublaj", help="V11: çevirilerden yerel ses motorlarıyla dublaj ses kanalı + eş zamanlı altyazı")
    p.add_argument("proje")
    p.add_argument("--dil", action="append", help="dil kodu (tekrarlanabilir); varsayılan: çevirisi olan bütün diller")
    p.add_argument("--dizin", help="paket klasörü; varsayılan build/<id>/")
    p.add_argument("--yalniz", help="yalnız bu parça (long, short ya da kimlik)")
    p.add_argument("--anahtar", action="append", help="parça kimliği=paketteki dosya adı (örn. short-v2-korea=short-1-korea)")
    p.add_argument("--onizleme", action="store_true", help="videonun dublajlı önizleme kopyasını da yaz")
    p.add_argument("--denetle", action="store_true", help="konuşma tanımayla (faster-whisper) anlaşılırlık ölç")
    p = sub.add_parser("topluluk", help="V6: topluluk gönderisi, anket ve sabit yorum taslakları (gönderilmez)")
    p.add_argument("proje")
    sub.add_parser("tazele", help="V8: yayımlanmış videoların rakamlarını güncel veriyle karşılaştır, güncelleme taslağı")
    p = sub.add_parser("kes", help="V9: uzun videodan 5–6 Short kes + haftalık yayın planı (hiçbir şey yüklenmez)")
    p.add_argument("proje")
    p.add_argument("--dizin", required=True, help="paket klasörü (uzun-video.mp4 + uzun-video-altyazi.en.srt)")
    p.add_argument("--adet", type=int, default=6)
    p.add_argument("--zaman", help="uzun videonun yayın zamanı (TR), ör. 2026-12-25T02:00; plan tarihleri için")
    p = sub.add_parser("panel", help="V10: kanal paneli (statik HTML, dış kaynak yok)")
    p.add_argument("--rapor", default="build/raporlar", help="haftalık rapor klasörü (<tarih>.json, tutma.json)")
    p.add_argument("--cikti", help="varsayılan: <rapor>/panel.html")
    sub.add_parser("beceriler", help="gizli mizah-duygu beceri deposunu .beceriler/ altına al (git'e girmez)")
    p = sub.add_parser("short-deney", help="V14: eski/yeni format Short tutma karşılaştırması ve karar (salt okunur)")
    p.add_argument("--rapor", default="build/raporlar", help="haftalık rapor JSON'u ya da klasörü")
    p.add_argument("--canli", action="store_true", help="raporu dosyadan değil, o an API'den oku")
    p.add_argument("--cikti", default=None, help="varsayılan: rapor klasörü")
    p = sub.add_parser("uzun-tutma", help="V15: uzun video tutma ölçümü; --kontrol ile paket kuralı denetimi")
    p.add_argument("--rapor", default="build/raporlar")
    p.add_argument("--canli", action="store_true")
    p.add_argument("--cikti", default=None)
    p.add_argument("--paket", action="append", default=[], help="ölçümde V15 kurallarını denetlemek için paket klasörü")
    p.add_argument("--kontrol", help="yalnız bu paketin uzun videosunu V15 kurallarına göre denetle")
    p = sub.add_parser("dil-getirisi", help="V16: dil başına izlenme payı (ülke vekili) ve dublaj maliyeti (salt okunur)")
    p.add_argument("--veri", default="build/raporlar/dil-verisi.json", help="önceden toplanmış veri")
    p.add_argument("--canli", action="store_true", help="veriyi o an topla (Analytics + 1 Data API birimi)")
    p.add_argument("--gun", type=int, default=28)
    p.add_argument("--dublaj-git", help="dublaj-cikti/* dalları alınmış yerel klon (maliyet tablosu için)")
    p.add_argument("--cikti", default="build/raporlar")
    p = sub.add_parser("vay-kalibre", help="V17: 'vay be' puanı ile gerçek izlenme ilişkisi ve eşik önerisi (salt okunur)")
    p.add_argument("--rapor", default="build/raporlar")
    p.add_argument("--canli", action="store_true")
    p.add_argument("--kayit", default=None, help="puan kaydı (varsayılan data/vay-puanlari.yaml)")
    p.add_argument("--cikti", default=None)
    p = sub.add_parser("karar-raporu", help="V18: 4 haftalık karar raporu (haftalık rapor klasöründen, salt okunur)")
    p.add_argument("--rapor", default="build/raporlar", help="haftalık rapor klasörü")
    p.add_argument("--cikti", default=None)
    p = sub.add_parser("saat-plani", help="V20: YPP izlenme saati hızı, gereken hız, kaldıraçlar, trafik kaynağı")
    p.add_argument("--rapor", default="build/raporlar")
    p.add_argument("--canli", action="store_true", help="raporu dosyadan değil o an oku (yalnız okuma)")
    p.add_argument("--trafik", action="store_true", help="uzun videoların trafik kaynağını o an oku (Analytics)")
    p.add_argument("--cikti", default=None)
    p = sub.add_parser("takvim", help="V22: önümüzdeki günlerin yayın takvimi: çakışma, boş gün, konu serisi (salt okunur)")
    p.add_argument("--gun", type=int, default=14)
    p.add_argument("--kuyruk", help="V12 kuyruk dosyası (yüklenmemiş onaylı öğeler)")
    p.add_argument("--cevrimdisi", action="store_true", help="kanalı okuma, yalnız kuyruk")
    p.add_argument("--cikti", help="varsayılan build/takvim.md")
    p.add_argument("--oner", type=int, default=0, help="V23: bu kadar yeni Short için boş yuva öner")
    p.add_argument("--aile", default="bilinmeyen", help="V23: önerilecek Short'ların konu ailesi (seri kuralı için)")
    p = sub.add_parser("onkontrol", help="V13: üretim/yükleme öncesi GitHub oturumu, dal, model, disk kontrolü")
    p.add_argument("tur", choices=["uretim", "yukleme"])
    p.add_argument("--dal", help="yükleme: paket dalı (paket/<ad>)")
    p.add_argument("--dizin", help="yükleme: paket klasörü (disk hesabı için)")
    p.add_argument("--yerel", action="store_true", help="yükleme bu makinede yapılacak (YouTube sırları gerekir)")
    p.add_argument("--beceriler", action="store_true", help="üretim: gizli beceri deposu erişimini de dene")
    p.add_argument("--uzak", help="depo adresi (varsayılan: origin, yoksa GitHub adresi)")
    from .yayin.cli import add_parsers, run
    add_parsers(sub)
    args = ap.parse_args(argv)
    if getattr(args, "yayin_cmd", None):
        return run(args)

    if args.cmd in ("short-deney", "uzun-tutma"):
        from pathlib import Path as _P
        from .olcum import live_report, load_report
        if args.cmd == "uzun-tutma" and args.kontrol:
            from .uzun_tutma import check_package
            ok, text = check_package(_P(args.kontrol))
            print(text)
            return 0 if ok else 1
        try:
            data = live_report() if args.canli else load_report(_P(args.rapor))
        except (FileNotFoundError, OSError) as err:
            print("RAPOR YOK:", err)
            return 3
        out = _P(args.cikti) if args.cikti else (_P(args.rapor) if _P(args.rapor).is_dir() else _P(args.rapor).parent)
        if args.cmd == "short-deney":
            from . import short_deney as mod
            res = mod.analyze(data)
        else:
            from . import uzun_tutma as mod
            from .yayin.paket import discover
            srts = {i.title: i.srt.read_text(encoding="utf-8") for f in args.paket
                    for i in discover(_P(f), use_probe=False) if i.kind == "long" and i.srt}
            rdir = _P(args.rapor) if _P(args.rapor).is_dir() else _P(args.rapor).parent
            res = mod.measure(data, mod.load_curves(rdir), srts)
        for path in mod.write(res, out):
            print(path)
        print(f"Karar: {res['karar']} — {res['gerekce']}")
        return 0
    if args.cmd == "takvim":
        from pathlib import Path as _P
        from .takvim import calistir as takvim
        return takvim(args.gun, _P(args.kuyruk) if args.kuyruk else None, args.cevrimdisi,
                      _P(args.cikti) if args.cikti else None, suggest_n=args.oner, family=args.aile)
    if args.cmd == "saat-plani":
        import datetime as _dt
        from pathlib import Path as _P
        from . import saat_plani as sp
        from .olcum import live_report, load_report
        from .karar_raporu import reports
        try:
            data = live_report() if args.canli else load_report(_P(args.rapor))
        except (FileNotFoundError, OSError) as err:
            print("RAPOR YOK:", err)
            return 3
        rdir = _P(args.rapor) if _P(args.rapor).is_dir() else _P(args.rapor).parent
        older = [r for r in (reports(rdir) if rdir.is_dir() else []) if r["donem"][1] < data["donem"][1]]
        trafik = None
        if args.trafik:
            from .yayin.cli import _client
            ids = [v["id"] for v in data["videolar"] if v["tur"] == "long"]
            trafik = sp.traffic(_client(), ids, *(_dt.date.fromisoformat(x) for x in data["donem"]))
        res = sp.plan(data, older[-1] if older else None, trafik)
        for path in sp.write(res, _P(args.cikti) if args.cikti else rdir):
            print(path)
        print(f"{res['karar']} — {res['gerekce']}")
        return 0
    if args.cmd == "karar-raporu":
        from pathlib import Path as _P
        from . import karar_raporu as kr
        res = kr.build(_P(args.rapor))
        for path in kr.write(res, _P(args.cikti or args.rapor)):
            print(path)
        for a, b, c in res.get("kararlar", []):
            print(f"- {a}: {b}")
        return 3 if res.get("rapor_yok") else 0
    if args.cmd == "vay-kalibre":
        from pathlib import Path as _P
        from . import vay_kalibre as vk
        from .olcum import live_report, load_report
        try:
            scores = vk.load_scores(_P(args.kayit) if args.kayit else vk.KAYIT)
            data = live_report() if args.canli else load_report(_P(args.rapor))
        except (FileNotFoundError, OSError, ValueError) as err:
            print("OKUNAMADI:", err)
            return 3
        out = _P(args.cikti) if args.cikti else (_P(args.rapor) if _P(args.rapor).is_dir() else _P(args.rapor).parent)
        res = vk.analyze(data, scores)
        for path in vk.write(res, out):
            print(path)
        print("Short:", res["gruplar"]["short"]["karar"], "| Uzun:", res["gruplar"]["long"]["karar"])
        return 0
    if args.cmd == "dil-getirisi":
        import json as _json
        from pathlib import Path as _P
        from . import dil_getirisi as dg
        raw = None
        if args.canli:
            from .yayin.cli import _client
            from .yayin.google import ApiError, MissingCredentials
            try:
                raw = dg.collect(_client(), days=args.gun)
            except (ApiError, MissingCredentials) as err:
                print("VERİ ALINAMADI:", err)
                return 3
            data = raw
        else:
            if not _P(args.veri).is_file():
                print(f"VERİ YOK: {args.veri} (önce --canli ile toplayın; haftalık rapor iş akışı yazar)")
                return 3
            data = _json.loads(_P(args.veri).read_text(encoding="utf-8"))
        reports = dg.dub_reports_from_git(_P(args.dublaj_git)) if args.dublaj_git else []
        res = dg.analyze(data, reports)
        for path in dg.write(res, _P(args.cikti), raw):
            print(path)
        return 0
    if args.cmd == "onkontrol":
        from . import onkontrol
        from pathlib import Path as _P
        remote = args.uzak
        if not remote:
            code, out, _ = onkontrol._run(["git", "remote", "get-url", "origin"], cwd=config.ROOT)
            remote = out.strip() if code == 0 and out.strip() else onkontrol.DEPO
        if args.tur == "uretim":
            from .viral import DEPO as BECERI
            res = onkontrol.uretim(config.ROOT, remote, beceri_depo=BECERI if args.beceriler else None)
        else:
            res = onkontrol.yukleme(args.dal, _P(args.dizin) if args.dizin else None, remote, args.yerel)
        print(res.markdown())
        return 1 if res.errors else 0
    if args.cmd == "veri":
        from .data import fetch
        for w in fetch(args.datasets or None, force=args.zorla):
            print("UYARI:", w)
        print("Veri kesitleri güncel:", config.EXTRACTS_DIR)
        return 0
    if args.cmd == "model":
        from .tts import ensure_model
        ensure_model()
        return 0
    if args.cmd == "dogrula":
        from .factcheck import check_project
        from .script import load_project
        report = check_project(load_project(args.proje))
        print(report.markdown())
        return 0 if report.ok else 1
    if args.cmd == "kalite":
        from .quality import run_gate
        from .script import load_project
        if load_project(args.proje).v2:
            print("V2/V3 projelerinde kalite kapısı üretimle birlikte çalışır: python -m hat uret", args.proje)
            return 0
        gate = run_gate(load_project(args.proje), built=None)
        print(gate.markdown())
        return 0 if gate.ok else 1
    if args.cmd == "uret":
        from .script import load_project
        if load_project(args.proje).v2:
            from .v2.build import build_project_v2
            return build_project_v2(args.proje, draft=args.taslak, only=args.yalniz)
        from .build import build_project
        return build_project(args.proje, only=args.yalniz, draft=args.taslak)
    if args.cmd == "varyant":
        from .varyant import calistir
        return calistir(args.proje)
    if args.cmd == "radar":
        from .radar import calistir as radar
        return radar(args.tarih, args.cevrimdisi, not args.kaydetme, args.rapor)
    if args.cmd == "ceviri":
        from .ceviri import calistir as ceviri
        return ceviri(args.proje, args.dizin)
    if args.cmd == "dublaj":
        from .dublaj import calistir as dublaj
        return dublaj(args.proje, args.dil, args.dizin, args.yalniz, args.anahtar, args.onizleme, args.denetle)
    if args.cmd == "topluluk":
        from .topluluk import calistir as topluluk
        return topluluk(args.proje)
    if args.cmd == "tazele":
        from .tazele import calistir as tazele
        return tazele()
    if args.cmd == "kes":
        from .kes import calistir as kes
        return kes(args.proje, args.dizin, args.adet, args.zaman)
    if args.cmd == "panel":
        from .panel import calistir as panel
        return panel(args.rapor, args.cikti)
    if args.cmd == "beceriler":
        from .viral import getir
        return getir()
    if args.cmd == "viral":
        from .viral import calistir
        return calistir(args.proje, args.rapor)
    if args.cmd == "ozgunluk":
        from .ozgunluk import content_checks, registry_checks
        from .quality import Gate
        from .script import load_project
        project = load_project(args.proje)
        g = Gate()
        if project.v3:
            content_checks(g, project)
        from .short_kurallari import denetle as short_kurallari
        short_kurallari(g, project)
        registry_checks(g, project)
        print(g.markdown())
        return 0 if g.ok else 2
    if args.cmd == "ozgunluk-kaydet":
        from .ozgunluk import register
        from .script import load_project
        project = load_project(args.proje)
        out = config.BUILD_DIR / project.id
        thumbs = {p.id: (out / ("kucuk-resim.png" if p.kind == "long" else f"{p.id}-kapak.png"))
                  for p in project.pieces()}
        for kv in args.kucuk_resim:
            k, _, v = kv.partition("=")
            thumbs[k] = v
        print(register(project, thumbs))
        return 0
    if args.cmd == "kimlik":
        from .brand import build_brand
        print(build_brand())
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

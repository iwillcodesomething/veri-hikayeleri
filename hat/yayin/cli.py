"""Komutlar: yayinla, rapor, paket-bol, paket-birlestir, paket-gonder."""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

MIN_LEAD = dt.timedelta(minutes=15)


def add_parsers(sub) -> None:
    p = sub.add_parser("yayinla", help="paketi YouTube'a yükle (varsayılan: yalnız deneme, hiçbir şey gönderilmez)")
    p.add_argument("dizin", help="paket klasörü (…-yukleme-metni.txt dosyalarının olduğu yer)")
    p.add_argument("--zaman", help="ilk yayın zamanı; saat dilimi yazılmazsa İstanbul saati (örn. 2026-12-23T02:00)")
    p.add_argument("--takvim", choices=["v3", "v2", "birlikte"], default="v3",
                   help="v3: uzun video önce, Short'lar sonraki günlere birer; v2: Short önce, uzun video 48 sa sonra, "
                        "kalan Short'lar günde bir; birlikte: hepsi aynı anda")
    p.add_argument("--aralik-saat", type=float, default=24.0, help="v3/v2 takviminde adım (saat)")
    p.add_argument("--gizlilik", choices=["private", "unlisted", "public"],
                   help="zaman verilmezse zorunlu (gerçek yüklemede)")
    p.add_argument("--yalniz", help="yalnız bu öğeler, virgülle (örn. uzun-video,short-1-peak)")
    p.add_argument("--sentetik", action="store_true",
                   help="'gerçekçi değiştirilmiş/sentetik içerik' bildirimi (bu kanalda normalde gerekmez)")
    p.add_argument("--sonuc", help="sonuç dosyası (varsayılan: <dizin>/yayin-sonucu.json)")
    p.add_argument("--kucuk-resim-bekle", type=float, default=20.0, help="Short işlenmesini bekleme süresi (dk)")
    p.add_argument("--gercek", action="store_true", help="GERÇEKTEN yükle (yoksa yalnız denetim ve plan)")
    p.set_defaults(yayin_cmd="yayinla")

    p = sub.add_parser("rapor", help="salt okunur izlenme raporu (markdown + json)")
    p.add_argument("--gun", type=int, default=28)
    p.add_argument("--cikti", default="build/raporlar")
    p.set_defaults(yayin_cmd="rapor")

    p = sub.add_parser("tutma", help="V1: salt okunur izlenme eğrisi analizi ve bir sonraki senaryo için kurallar")
    p.add_argument("--gun", type=int, default=28)
    p.add_argument("--cikti", default="build/raporlar")
    p.add_argument("--en-cok", type=int, default=12, help="en çok izlenen kaç video incelensin")
    p.add_argument("--paket", action="append", default=[], help="SRT ile tam zaman eşlemesi için paket klasörü")
    p.set_defaults(yayin_cmd="tutma")

    p = sub.add_parser("duzen", help="V4: oynatma listeleri, Short→uzun bağlantıları, sabit yorum/bitiş ekranı planı")
    p.add_argument("--cikti", default="build/duzen")
    p.add_argument("--paket", action="append", default=[], help="sabit yorum için paket klasörü ('Our take:' satırı)")
    p.add_argument("--gercek", action="store_true", help="eksik oynatma listelerini GERÇEKTEN kur ve videoları ekle")
    p.set_defaults(yayin_cmd="duzen")

    p = sub.add_parser("yorumlar", help="V6: son yorumları salt okunur oku, türüne ayır, cevap taslağı yaz")
    p.add_argument("--cikti", default="build/raporlar")
    p.add_argument("--en-cok", type=int, default=100)
    p.set_defaults(yayin_cmd="yorumlar")

    p = sub.add_parser("tazele-uygula", help="V8: tazele.json'daki güncelleme satırını video açıklamalarına ekle")
    p.add_argument("json", nargs="?", default="build/tazele.json")
    p.add_argument("--gercek", action="store_true", help="açıklamaları GERÇEKTEN güncelle (yalnız Ekrem'in onayıyla)")
    p.set_defaults(yayin_cmd="tazele-uygula")

    p = sub.add_parser("yerellestir", help="V11: yayımlanmış videolara çeviri altyazısı + yerel başlık/açıklama")
    p.add_argument("dizin", help="paket klasörü (<anahtar>-yerel.json, <anahtar>-altyazi.<dil>.srt)")
    p.add_argument("--video", action="append", default=[], help="anahtar=video_kimliği (yoksa yayin-sonucu.json)")
    p.add_argument("--kota", type=int, default=8000, help="bu çalıştırmada harcanacak en fazla kota birimi")
    p.add_argument("--altyazisiz", action="store_true", help="yalnız yerel başlık/açıklama (altyazı yükleme yok)")
    p.add_argument("--gercek", action="store_true", help="GERÇEKTEN güncelle (yalnız Ekrem'in onayıyla)")
    p.set_defaults(yayin_cmd="yerellestir")

    p = sub.add_parser("paket-bol", help="paketi 95 MB parçalara böl (GitHub 100 MB sınırı)")
    p.add_argument("dizin")
    p.add_argument("cikti")
    p.set_defaults(yayin_cmd="paket-bol")

    p = sub.add_parser("paket-birlestir", help="parçaları birleştir ve SHA-256 ile doğrula")
    p.add_argument("dizin")
    p.set_defaults(yayin_cmd="paket-birlestir")

    p = sub.add_parser("paket-gonder", help="paketi paket/<ad> dalına it (yayın iş akışı oradan okur)")
    p.add_argument("dizin")
    p.add_argument("--dal", help="varsayılan: paket/<klasör adı>")
    p.add_argument("--uzak", default=None, help="git uzak adresi (varsayılan: bu deponun origin adresi)")
    p.set_defaults(yayin_cmd="paket-gonder")


def _client():
    from .google import Client, Credentials
    return Client(Credentials.from_env())


def check_access(client) -> list[str]:
    """Salt okunur erişim denetimi: token, kanal ve izinler. Sorun listesi döner."""
    from .google import API, ANALYTICS, SCOPES
    import datetime as _dt
    problems = []
    scopes = client.granted_scopes()
    names = {SCOPES[0]: "yükleme/küçük resim/altyazı", SCOPES[1]: "izlenme analizi"}
    for sc in SCOPES:
        print(f"İzin: {names[sc]}: {'var' if sc in scopes else 'YOK'}")
        if sc not in scopes:
            problems.append(f"'{names[sc]}' izni verilmemiş (refresh token yeniden alınmalı, YAYIN-KURULUM.md adım 5)")
    ch = client.get(f"{API}/channels", {"part": "snippet,statistics", "mine": "true"}, where="channels.list")
    if ch.get("items"):
        it = ch["items"][0]
        print(f"Kanal: {it['snippet']['title']} (abone {it.get('statistics', {}).get('subscriberCount', '?')}, "
              f"video {it.get('statistics', {}).get('videoCount', '?')})")
    else:
        problems.append("Bu hesapta YouTube kanalı yok (izin yanlış hesapla verilmiş olabilir)")
    if SCOPES[1] in scopes:
        from .google import ApiError
        today = _dt.date.today()
        try:
            client.get(ANALYTICS, {"ids": "channel==MINE", "startDate": (today - _dt.timedelta(days=7)).isoformat(),
                                   "endDate": today.isoformat(), "metrics": "views"}, where="reports.query")
            print("Analiz API: erişilebilir")
        except ApiError as err:
            msg = ("YouTube Analytics API Google Cloud projesinde etkin değil (Kitaplık → YouTube Analytics API → "
                   "Etkinleştir)") if err.reason == "accessNotConfigured" else f"Analiz API hatası: {err}"
            problems.append(msg)
    return problems


def _yayinla(args) -> int:
    from . import paket
    folder = Path(args.dizin)
    items = paket.discover(folder)
    if args.yalniz:
        wanted = {k.strip() for k in args.yalniz.split(",") if k.strip()}
        unknown = wanted - {i.key for i in items}
        if unknown:
            print("HATA: pakette olmayan öğe:", ", ".join(sorted(unknown)))
            return 1
        items = [i for i in items if i.key in wanted]
    errors, warnings = paket.validate(items)
    start = paket.parse_time(args.zaman) if args.zaman else None
    now = dt.datetime.now(dt.timezone.utc)
    if start and args.gizlilik and args.gizlilik != "private":
        errors.append("Zamanlanmış yayında gizlilik 'private' olmalı; YouTube videoyu o anda kendisi açar.")
    if start and start < now + MIN_LEAD:
        (errors if args.gercek else warnings).append(
            f"Yayın zamanı en az {MIN_LEAD.seconds // 60} dk ileride olmalı (verilen: {args.zaman})")
    if args.gercek and not start and not args.gizlilik:
        errors.append("Gerçek yüklemede --zaman ya da --gizlilik verin (yanlışlıkla herkese açık yayın olmasın).")
    entries = paket.schedule(items, start, args.takvim, args.gizlilik, args.aralik_saat)

    print(f"Paket: {folder}\nMod: {'GERÇEK YÜKLEME' if args.gercek else 'deneme (hiçbir şey gönderilmez)'}\n")
    print(paket.describe_plan(entries))
    for w in warnings:
        print("UYARI:", w)
    for e in errors:
        print("HATA:", e)
    if errors:
        print("\nPaket yüklenmeye hazır değil.")
        return 1
    if not args.gercek:
        sample = paket.video_body(entries[0].item, entries[0], args.sentetik) if entries else {}
        print("\nİlk öğe için YouTube'a gidecek bilgi (örnek):")
        print(json.dumps(sample, ensure_ascii=False, indent=2)[:3000])
        import os
        from .google import ENV_NAMES, ApiError
        if all(os.environ.get(n) for n in ENV_NAMES):
            print("\nErişim denetimi (salt okunur):")
            try:
                problems = check_access(_client())
            except (ApiError, RuntimeError) as err:
                problems = [str(err)]
            for p in problems:
                print("HATA:", p)
            if problems:
                return 3
        print("\nDeneme bitti. Gerçek yükleme için --gercek ekleyin.")
        return 0

    from .google import ApiError, MissingCredentials
    from .yukle import publish
    try:
        client = _client()
        res = publish(client, entries, Path(args.sonuc or folder / "yayin-sonucu.json"),
                      synthetic=args.sentetik, thumb_wait_min=args.kucuk_resim_bekle)
    except (ApiError, MissingCredentials, RuntimeError) as err:
        print("YÜKLEME DURDU:", err)
        return 3
    print("\nSonuç:")
    for key, v in res["videolar"].items():
        print(f"- {key}: {v['id']} ({v.get('gizlilik', '-')}, yayın {v.get('yayin_utc') or '-'} UTC)")
    return 0


def _rapor(args) -> int:
    from .google import ApiError, MissingCredentials
    from .rapor import collect, write_report
    try:
        data = collect(_client(), days=args.gun)
    except (ApiError, MissingCredentials) as err:
        print("RAPOR ALINAMADI:", err)
        return 3
    for p in write_report(data, Path(args.cikti)):
        print(p)
    return 0


def _tutma(args) -> int:
    from .google import ApiError, MissingCredentials
    from . import tutma
    from ..config import PROJECTS_DIR
    try:
        data = tutma.collect(_client(), days=args.gun, top_videos=args.en_cok, projects_dir=PROJECTS_DIR,
                             packages=[Path(p) for p in args.paket])
    except (ApiError, MissingCredentials) as err:
        print("EĞRİ ALINAMADI:", err)
        return 3
    for p in tutma.write(data, Path(args.cikti)):
        print(p)
    return 0


def _duzen(args) -> int:
    from .google import ApiError, MissingCredentials
    from . import duzen
    from ..ozgunluk import load_registry
    try:
        return duzen.run(_client(), load_registry(), Path(args.cikti), [Path(p) for p in args.paket], args.gercek)
    except (ApiError, MissingCredentials) as err:
        print("DÜZEN ALINAMADI:", err)
        return 3


def _yorumlar(args) -> int:
    from .google import ApiError, MissingCredentials
    from ..topluluk import read_comments, write_comments
    try:
        rows = read_comments(_client(), args.en_cok)
    except (ApiError, MissingCredentials) as err:
        print("YORUMLAR ALINAMADI:", err)
        return 3
    print(write_comments(rows, Path(args.cikti)))
    return 0


def _tazele_uygula(args) -> int:
    from .google import ApiError, MissingCredentials
    from .rapor import channel_videos
    from ..tazele import apply_updates, plan_updates
    data = json.loads(Path(args.json).read_text(encoding="utf-8"))
    try:
        client = _client()
        _, vids = channel_videos(client)
        plan = plan_updates(data, vids)
        if not plan:
            print("Güncellenecek video yok.")
            return 0
        apply_updates(client, plan, real=args.gercek)
    except (ApiError, MissingCredentials) as err:
        print("TAZELEME UYGULANAMADI:", err)
        return 3
    if not args.gercek:
        print("Deneme bitti; uygulamak için --gercek (yalnız Ekrem'in onayıyla).")
    return 0


def _yerellestir(args) -> int:
    from .google import ApiError, MissingCredentials
    from . import yerel
    folder = Path(args.dizin)
    ids = dict(v.split("=", 1) for v in args.video) or yerel.ids_from_results(folder)
    if not ids:
        print("Video kimliği yok: --video anahtar=kimlik verin ya da yayin-sonucu.json koyun.")
        return 2
    try:
        client = _client()
        p = yerel.plan(client, folder, ids, quota=args.kota, captions=not args.altyazisiz)
        yerel.apply(client, p, real=args.gercek)
    except (ApiError, MissingCredentials) as err:
        print("YERELLEŞTİRME YAPILAMADI:", err)
        return 3
    if not args.gercek:
        print("Deneme bitti; uygulamak için --gercek (yalnız Ekrem'in onayıyla).")
    return 0


def run(args) -> int:
    if args.yayin_cmd == "yerellestir":
        return _yerellestir(args)
    if args.yayin_cmd == "tazele-uygula":
        return _tazele_uygula(args)
    if args.yayin_cmd == "yorumlar":
        return _yorumlar(args)
    if args.yayin_cmd == "duzen":
        return _duzen(args)
    if args.yayin_cmd == "tutma":
        return _tutma(args)
    if args.yayin_cmd == "yayinla":
        return _yayinla(args)
    if args.yayin_cmd == "rapor":
        return _rapor(args)
    from . import tasima
    if args.yayin_cmd == "paket-bol":
        man = tasima.split(Path(args.dizin), Path(args.cikti))
        print(json.dumps(man, ensure_ascii=False, indent=2))
        return 0
    if args.yayin_cmd == "paket-birlestir":
        try:
            names = tasima.join(Path(args.dizin))
        except (ValueError, OSError) as err:
            print("HATA:", err)
            return 1
        print("Doğrulandı:", ", ".join(names))
        return 0
    if args.yayin_cmd == "paket-gonder":
        folder = Path(args.dizin)
        branch = args.dal or tasima.BRANCH_PREFIX + folder.resolve().name
        remote = args.uzak or subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True,
                                             text=True, check=True).stdout.strip()
        tasima.send(folder, branch, remote)
        print("Paket dalı:", branch)
        return 0
    print("bilinmeyen komut", file=sys.stderr)
    return 2

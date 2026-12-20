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
    from .yayin.cli import add_parsers, run
    add_parsers(sub)
    args = ap.parse_args(argv)
    if getattr(args, "yayin_cmd", None):
        return run(args)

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
            print("V2 projelerinde kalite kapısı üretimle birlikte çalışır: python -m hat uret", args.proje)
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
    if args.cmd == "kimlik":
        from .brand import build_brand
        print(build_brand())
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

"""Fiverr siparişi: müşterinin CSV/Excel dosyasını hattın okuyacağı kesite çevirir.

    python tools/musteri_verisi.py <dosya.csv|xlsx> <sipariş-kodu> --kaynak "Acme Corp, 2025 annual report"
        [--varlik-sutunu Country] [--yil-sutunu Year]

Çıktılar depoya GİRMEZ (.gitignore): data/extracts/musteri-<kod>.csv, data/sources.local.yaml,
data/manifest.local.json. Senaryoda veri seti adı: musteri-<kod>.

Desteklenen biçimler:
  * uzun tablo: varlık sütunu (ülke, ürün, bölge…) + yıl sütunu + sayısal sütunlar
  * varlık sütunu yoksa tek bir seri sayılır (varlık adı "Total")
  * yıl yerine tarih varsa (2024-03-31) yıl olarak çeyrek/ay yerine sıra numarası kullanılmaz:
    tarihi yıla çevirmek için önce müşteriden yıllık veri isteyin ya da sütunu elle düzeltin.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def slug(s: str) -> str:
    out = "".join(c.lower() if c.isalnum() else "_" for c in s.strip())
    return "_".join(p for p in out.split("_") if p)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dosya")
    ap.add_argument("kod", help="sipariş kodu, ör. fo123 (yalnız harf/rakam)")
    ap.add_argument("--kaynak", required=True, help="videoda gösterilecek kaynak satırı (müşterinin onayladığı)")
    ap.add_argument("--varlik-sutunu")
    ap.add_argument("--yil-sutunu", default=None)
    a = ap.parse_args(argv)
    src = Path(a.dosya)
    df = pd.read_excel(src) if src.suffix.lower() in (".xlsx", ".xls") else pd.read_csv(src)
    cols = {c: slug(str(c)) for c in df.columns}
    df = df.rename(columns=cols)
    ycol = slug(a.yil_sutunu) if a.yil_sutunu else next((c for c in df.columns if c in ("year", "yil", "yıl")), None)
    if not ycol or ycol not in df.columns:
        print("Yıl sütunu bulunamadı: --yil-sutunu ile verin.", file=sys.stderr)
        return 1
    ecol = slug(a.varlik_sutunu) if a.varlik_sutunu else None
    out = pd.DataFrame({"entity": df[ecol].astype(str) if ecol else "Total", "year": pd.to_numeric(df[ycol], errors="coerce")})
    for c in df.columns:
        if c in (ycol, ecol):
            continue
        v = pd.to_numeric(df[c].astype(str).str.replace(",", "").str.replace("%", ""), errors="coerce")
        if v.notna().any():
            out[c] = v
    out = out.dropna(subset=["year"]).astype({"year": int})
    ds = f"musteri-{slug(a.kod).replace('_', '')}"
    (DATA / "extracts").mkdir(parents=True, exist_ok=True)
    path = DATA / "extracts" / f"{ds}.csv"
    out.to_csv(path, index=False, float_format="%.10g")
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    srcs_file = DATA / "sources.local.yaml"
    srcs = yaml.safe_load(srcs_file.read_text(encoding="utf-8")) if srcs_file.exists() else {"datasets": {}}
    srcs["datasets"][ds] = {"title": f"Client data ({src.name})", "publisher": "Client", "homepage": "client-provided",
                            "license": "Client-provided, used with permission for this order",
                            "license_url": "", "credit": a.kaynak, "credit_short": a.kaynak, "kind": "local", "parts": []}
    srcs_file.write_text(yaml.safe_dump(srcs, allow_unicode=True, sort_keys=False), encoding="utf-8")
    man_file = DATA / "manifest.local.json"
    man = json.loads(man_file.read_text(encoding="utf-8")) if man_file.exists() else {"files": {}}
    man["files"][f"local:{ds}"] = {"dataset": ds, "sha256": sha, "bytes": src.stat().st_size,
                                   "downloaded": date.today().isoformat(), "file": src.name}
    man_file.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"veri seti: {ds}  ({len(out)} satır, varlıklar: {', '.join(sorted(out.entity.unique())[:8])})")
    print("sütunlar:", ", ".join(c for c in out.columns if c not in ("entity", "year")))
    print(f"yıllar: {out.year.min()}–{out.year.max()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

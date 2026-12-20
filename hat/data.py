"""Open-data download, provenance manifest, extracts and lookups.

The pipeline never reads the network while rendering: `fetch()` downloads the
raw files into the cache, records their SHA-256 in data/manifest.json and
writes small committed extracts (entity, year, columns) that everything else
reads.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

from . import config


# Client data for Fiverr orders stays out of git (this repository is public): it lives in these two
# git-ignored files and in data/extracts/musteri-*.csv, written by tools/musteri_verisi.py.
LOCAL_SOURCES = config.DATA_DIR / "sources.local.yaml"
LOCAL_MANIFEST = config.DATA_DIR / "manifest.local.json"


def load_sources(path: Path = config.SOURCES_FILE, include_local: bool = True) -> dict:
    with open(path, encoding="utf-8") as fh:
        out = yaml.safe_load(fh)["datasets"]
    if include_local and path == config.SOURCES_FILE and LOCAL_SOURCES.exists():
        with open(LOCAL_SOURCES, encoding="utf-8") as fh:
            out.update((yaml.safe_load(fh) or {}).get("datasets", {}))
    return out


def _cache_path(url: str) -> Path:
    name = url.rstrip("/").split("/")[-1]
    digest = hashlib.sha1(url.encode()).hexdigest()[:10]
    return config.CACHE_DIR / "raw" / f"{digest}-{name}"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(include_local: bool = True) -> dict:
    man = {"files": {}}
    if config.MANIFEST_FILE.exists():
        man = json.loads(config.MANIFEST_FILE.read_text(encoding="utf-8"))
    if include_local and LOCAL_MANIFEST.exists():
        man["files"].update(json.loads(LOCAL_MANIFEST.read_text(encoding="utf-8")).get("files", {}))
    return man


def save_manifest(manifest: dict) -> None:
    config.MANIFEST_FILE.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def download(url: str, force: bool = False) -> Path:
    target = _cache_path(url)
    if target.exists() and not force:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=300) as resp, open(tmp, "wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    tmp.replace(target)
    return target


def _record(manifest: dict, dataset_id: str, url: str, path: Path) -> list[str]:
    """Store provenance; return warnings when a file changed since last time."""
    warnings = []
    sha = _sha256(path)
    prev = manifest["files"].get(url)
    if prev and prev["sha256"] != sha:
        warnings.append(f"{dataset_id}: kaynak dosya değişmiş ({url}); kesit yeniden üretildi")
    if not prev or prev["sha256"] != sha:
        manifest["files"][url] = {
            "dataset": dataset_id,
            "sha256": sha,
            "bytes": path.stat().st_size,
            "fetched_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    return warnings


def build_extract(dataset_id: str, spec: dict, paths: dict[str, Path]) -> pd.DataFrame:
    """Turn downloaded raw files into a tidy wide table: entity, year, cols…"""
    kind = spec["kind"]
    if kind == "owid_csv":
        part = next(p for p in spec["parts"] if p.get("role") is None)
        raw = pd.read_csv(paths[part["url"]], low_memory=False)
        cols = [c for c in part["columns"] if c in raw.columns]
        missing = set(part["columns"]) - set(cols)
        if missing:
            raise ValueError(f"{dataset_id}: eksik sütunlar {sorted(missing)}")
        df = raw[["country", "year", *cols]].rename(columns={"country": "entity"})
        if spec.get("min_year"):
            df = df[df.year >= spec["min_year"]]
        return df.sort_values(["entity", "year"]).reset_index(drop=True)
    if kind == "ddf":
        names_part = next(p for p in spec["parts"] if p.get("role") == "names")
        names_df = pd.read_csv(paths[names_part["url"]])
        names = dict(zip(names_df[names_part["key"]], names_df[names_part["name"]]))
        names.update(spec.get("global_names", {}))
        # Optional constant per-entity attributes (e.g. UN membership), mapped by display name.
        ent_cols = {as_: dict(zip(names_df[names_part["name"]], names_df[src].map(
            lambda v: 1.0 if str(v).upper() == "TRUE" else (0.0 if str(v).upper() == "FALSE" else v))))
            if src in names_df.columns else {}
            for as_, src in (names_part.get("entity_columns") or {}).items()}
        frames: dict[str, list[pd.DataFrame]] = {}
        for p in spec["parts"]:
            if p.get("role"):
                continue
            raw = pd.read_csv(paths[p["url"]])
            part = pd.DataFrame({
                "entity": raw[p["key"]].map(names),
                "year": raw["time"].astype(int),
                p["as"]: raw[p["value"]].astype(float),
            })
            if part.entity.isna().any():
                unknown = raw.loc[part.entity.isna(), p["key"]].unique()[:5]
                raise ValueError(f"{dataset_id}: adı bilinmeyen varlıklar {list(unknown)}")
            frames.setdefault(p["as"], []).append(part)
        merged = None
        for col, parts in frames.items():
            frame = pd.concat(parts, ignore_index=True)
            merged = frame if merged is None else merged.merge(frame, on=["entity", "year"], how="outer")
        for d in spec.get("derived_columns", []):
            # Documented, reproducible arithmetic on the source columns (e.g. rural = total - urban).
            merged[d["as"]] = merged.eval(d["expr"])
        for as_, mapping in ent_cols.items():
            merged[as_] = merged.entity.map(mapping)
        if spec.get("min_year"):
            merged = merged[merged.year >= spec["min_year"]]
        if spec.get("max_year"):
            merged = merged[merged.year <= spec["max_year"]]
        return merged.sort_values(["entity", "year"]).reset_index(drop=True)
    raise ValueError(f"{dataset_id}: bilinmeyen tür {kind}")


def fetch(dataset_ids: list[str] | None = None, force: bool = False) -> list[str]:
    sources = load_sources(include_local=False)
    manifest = load_manifest(include_local=False)
    warnings: list[str] = []
    config.EXTRACTS_DIR.mkdir(parents=True, exist_ok=True)
    for ds_id, spec in sources.items():
        if dataset_ids and ds_id not in dataset_ids:
            continue
        paths = {}
        for part in spec["parts"]:
            paths[part["url"]] = download(part["url"], force=force)
            warnings += _record(manifest, ds_id, part["url"], paths[part["url"]])
        df = build_extract(ds_id, spec, paths)
        df.to_csv(config.EXTRACTS_DIR / f"{ds_id}.csv", index=False, float_format="%.10g")
        for part in spec["parts"]:
            if part.get("role") == "codebook":
                cb = pd.read_csv(paths[part["url"]])
                keep = cb[cb.iloc[:, 0].isin(df.columns)]
                keep.to_csv(config.EXTRACTS_DIR / f"{ds_id}.codebook.csv", index=False)
    save_manifest(manifest)
    return warnings


@lru_cache(maxsize=None)
def table(dataset_id: str) -> pd.DataFrame:
    path = config.EXTRACTS_DIR / f"{dataset_id}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} yok: önce `python -m hat veri` çalıştırın")
    return pd.read_csv(path)


class DataError(LookupError):
    pass


def value(dataset_id: str, entity: str, year: int, column: str) -> float:
    df = table(dataset_id)
    if column not in df.columns:
        raise DataError(f"{dataset_id}: '{column}' sütunu yok")
    row = df[(df.entity == entity) & (df.year == int(year))]
    if row.empty:
        raise DataError(f"{dataset_id}: {entity} {year} satırı yok")
    v = row.iloc[0][column]
    if pd.isna(v):
        raise DataError(f"{dataset_id}: {entity} {year} {column} boş")
    return float(v)


def series(dataset_id: str, entity: str, column: str, start: int | None = None, end: int | None = None) -> pd.Series:
    df = table(dataset_id)
    s = df[df.entity == entity].set_index("year")[column].dropna()
    if start is not None:
        s = s[s.index >= start]
    if end is not None:
        s = s[s.index <= end]
    if s.empty:
        raise DataError(f"{dataset_id}: {entity} {column} serisi boş")
    return s.astype(float)


def aggregates(dataset_id: str) -> set[str]:
    """Display names of aggregate rows (World, continents) for a dataset."""
    spec = load_sources().get(dataset_id, {})
    return set((spec.get("global_names") or {}).values()) | {"World"}


@dataclass
class Credit:
    dataset_id: str
    short: str
    full: str
    license: str
    homepage: str


def credit(dataset_id: str) -> Credit:
    spec = load_sources()[dataset_id]
    return Credit(dataset_id, spec["credit_short"], spec["credit"], spec["license"], spec["homepage"])

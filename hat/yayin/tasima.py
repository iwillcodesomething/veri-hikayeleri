"""Büyük paketleri GitHub üzerinden taşır.

GitHub tek dosyada 100 MB'yi kabul etmez; uzun video ~200 MB. Bu yüzden paket,
`paket/<ad>` adlı ayrı (geçmişsiz) bir dala 95 MB'lik parçalar hâlinde konur.
Yayın iş akışı dalı indirir, parçaları birleştirir ve SHA-256 ile doğrular.
Yükleme bittikten sonra dal silinebilir; ana depo büyümez.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

PART = 95 * 1024 * 1024
MANIFEST = "paket.json"
BRANCH_PREFIX = "paket/"
SKIP = {".DS_Store"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def split(src: Path, out: Path, part: int = PART) -> dict:
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(src.iterdir()):
        if not p.is_file() or p.name in SKIP or p.name == MANIFEST:
            continue
        rec = {"ad": p.name, "boyut": p.stat().st_size, "sha256": sha256(p), "parcalar": []}
        if rec["boyut"] <= part:
            shutil.copy2(p, out / p.name)
        else:
            with p.open("rb") as f:
                n = 0
                for block in iter(lambda: f.read(part), b""):
                    name = f"{p.name}.parca{n:03d}"
                    (out / name).write_bytes(block)
                    rec["parcalar"].append(name)
                    n += 1
        files.append(rec)
    man = {"surum": 1, "dosyalar": files}
    (out / MANIFEST).write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return man


def join(folder: Path) -> list[str]:
    """Parçaları birleştirir, her dosyanın SHA-256'sını denetler. Hata varsa ValueError."""
    folder = Path(folder)
    man = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    names = []
    for rec in man["dosyalar"]:
        name = rec["ad"]
        if "/" in name or name.startswith("."):
            raise ValueError(f"geçersiz dosya adı: {name}")
        target = folder / name
        if rec["parcalar"]:
            with target.open("wb") as out:
                for part in rec["parcalar"]:
                    if "/" in part:
                        raise ValueError(f"geçersiz parça adı: {part}")
                    out.write((folder / part).read_bytes())
            for part in rec["parcalar"]:
                (folder / part).unlink()
        if not target.is_file():
            raise ValueError(f"eksik dosya: {name}")
        if target.stat().st_size != rec["boyut"] or sha256(target) != rec["sha256"]:
            raise ValueError(f"bozuk dosya (SHA-256 tutmuyor): {name}")
        names.append(name)
    return names


def _git(args, cwd, env=None):
    subprocess.run(["git", *args], cwd=cwd, check=True, env=env)


def send(src: Path, branch: str, remote: str, batch_bytes: int = 190 * 1024 * 1024, log=print) -> None:
    """Paketi `branch` dalına parça parça iter (her itişte en çok ~190 MB, 413 hatasına karşı)."""
    if not branch.startswith(BRANCH_PREFIX):
        raise ValueError(f"dal adı '{BRANCH_PREFIX}' ile başlamalı")
    with tempfile.TemporaryDirectory(prefix="paket-") as tmp:
        work = Path(tmp) / "depo"
        split(src, work)
        _git(["init", "-q", "-b", "paket"], work)
        _git(["config", "user.name", os.environ.get("GIT_AUTHOR_NAME", "Claude")], work)
        _git(["config", "user.email", os.environ.get("GIT_AUTHOR_EMAIL", "noreply@anthropic.com")], work)
        files = sorted(p for p in work.iterdir() if p.is_file())
        batches, cur, size = [], [], 0
        for p in sorted(files, key=lambda x: x.name == MANIFEST):  # bildirim en son
            s = p.stat().st_size
            if cur and size + s > batch_bytes:
                batches.append(cur)
                cur, size = [], 0
            cur.append(p.name)
            size += s
        batches.append(cur)
        for n, names in enumerate(batches, 1):
            _git(["add", "--", *names], work)
            _git(["commit", "-q", "-m", f"Paket {src.name}: {n}/{len(batches)}"], work)
            # zorla itme yok: aynı adlı dal varsa itiş reddedilir, eski paket ezilmez
            _git(["push", "-q", remote, f"HEAD:refs/heads/{branch}"], work)
            log(f"itildi {n}/{len(batches)}: {', '.join(names)}")

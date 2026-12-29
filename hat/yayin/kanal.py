"""İki kanal, tek Google projesi: yüklemeden önce token'ın doğru kanala ait olduğunu denetler.

Beklenen kanal kimliği data/kanallar.json'dan: `kimlik` ya da o kanalın `ornek_video`sunun channelId'si.
Beklenen kimlik bulunamazsa ya da token başka kanala aitse KanalHatasi: hiçbir şey yüklenmez.
"""
from __future__ import annotations

import json
from pathlib import Path

from .google import API, Client

KAYIT = Path(__file__).resolve().parents[2] / "data" / "kanallar.json"
VARSAYILAN = "ana"


class KanalHatasi(RuntimeError):
    pass


def kayit(path: Path | None = None) -> dict:
    path = path or KAYIT
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def token_kanali(client: Client) -> str:
    d = client.get(f"{API}/channels", {"part": "id", "mine": "true"}, where="channels.list")
    items = d.get("items") or []
    if not items:
        raise KanalHatasi("bu token'a bağlı YouTube kanalı yok")
    return items[0]["id"]


def beklenen(client: Client, kanal: str, path: Path | None = None) -> str:
    k = kayit(path).get(kanal)
    if not isinstance(k, dict):
        raise KanalHatasi(f"{kanal!r} kanalı data/kanallar.json'da tanımlı değil")
    if k.get("kimlik"):
        return k["kimlik"]
    if k.get("ornek_video"):
        d = client.get(f"{API}/videos", {"part": "snippet", "id": k["ornek_video"]}, where="videos.list")
        items = d.get("items") or []
        if items:
            return items[0]["snippet"]["channelId"]
        raise KanalHatasi(f"{kanal!r} kanalının örnek videosu {k['ornek_video']} okunamadı")
    raise KanalHatasi(f"{kanal!r} kanalının kimliği data/kanallar.json'da yok; yükleme yapılmaz")


def dogrula(client: Client, kanal: str | None = None, path: Path | None = None) -> str:
    """Token kanalı beklenenle aynıysa kanal kimliğini döner; değilse KanalHatasi."""
    kanal = kanal or getattr(client.creds, "kanal", VARSAYILAN) or VARSAYILAN
    gercek, bekle = token_kanali(client), beklenen(client, kanal, path)
    if gercek != bekle:
        raise KanalHatasi(f"token {gercek} kanalına ait, {kanal!r} için beklenen {bekle}: yükleme yapılmadı")
    return gercek

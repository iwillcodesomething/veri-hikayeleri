"""YouTube İş Ortağı Programı (YPP) eşikleri, tek yerde.

Kaynak: https://support.google.com/youtube/answer/12843009 (28 Aralık 2026'da okundu).
- 1 Şubat 2027'den itibaren yeni başvurular için reklam geliri kademesi: 1.000 abone + son 365 günde 8.000 nitelikli
  izlenme saati ya da son 90 günde 20 milyon nitelikli Short izlenmesi. Shorts Creator Pool'dan aylık kazanç için
  son 90 günde 10 milyon Short izlenmesi sürdürülmeli. Zaten YPP'de olanlar etkilenmez.
- Önceki kural (31 Ocak 2027'ye kadar): 1.000 abone + 4.000 saat ya da 10 milyon Short izlenmesi.
- Fan desteği kademesi değişmedi: 500 abone + 3.000 saat (son 1 yıl) ya da 3 milyon Short izlenmesi (90 gün).

Kanal 2027 başında eski eşiklere yetişemeyeceği için raporlar yeni eşiği hedef alır (`reklam_esigi`).
"""
from __future__ import annotations

import datetime as dt

DEGISIM_TARIHI = dt.date(2027, 2, 1)

ABONE = 1000
SAAT = 8000              # 1 Şubat 2027'den itibaren
SHORT_IZLENME = 20_000_000
ESKI_SAAT = 4000         # 31 Ocak 2027'ye kadar
ESKI_SHORT_IZLENME = 10_000_000
SHORTS_HAVUZU_IZLENME = 10_000_000

FAN_ABONE = 500
FAN_SAAT = 3000
FAN_SHORT_IZLENME = 3_000_000


def reklam_esigi(gun: dt.date | None = None) -> dict:
    """Verilen günde yeni başvuru için reklam geliri eşiği (gün verilmezse yeni kural)."""
    if gun is not None and gun < DEGISIM_TARIHI:
        return {"abone": ABONE, "saat": ESKI_SAAT, "short_izlenme": ESKI_SHORT_IZLENME}
    return {"abone": ABONE, "saat": SAAT, "short_izlenme": SHORT_IZLENME}


def _tr(n: int) -> str:
    return f"{n:,}".replace(",", ".")


SAAT_YAZI = _tr(SAAT)      # "8.000"
ABONE_YAZI = _tr(ABONE)    # "1.000"

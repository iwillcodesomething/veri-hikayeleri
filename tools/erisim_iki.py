"""GEÇİCİ, salt okunur: iki kanalda yükleme yolu hazır mı (izinler, kanal kimliği)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hat.yayin.cli import _client, check_access  # noqa: E402
from hat.yayin.kanal import dogrula  # noqa: E402

rc = 0
for k in ("ana", "global"):
    print(f"== {k}")
    c = _client(k)
    p = check_access(c)
    print("Sorunlar:", p or "yok")
    print("Kanal kimliği denetimi:", k, "=", dogrula(c, k))
    rc |= bool(p)
sys.exit(rc)

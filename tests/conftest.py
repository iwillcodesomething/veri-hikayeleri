import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


import json  # noqa: E402

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _kanal_kaydi(tmp_path, monkeypatch):
    """Yükleme öncesi kanal denetimi testlerde sahte kimliklerle çalışsın (gerçek data/kanallar.json okunmaz)."""
    from hat.yayin import kanal
    f = tmp_path / "kanallar-test.json"
    f.write_text(json.dumps({"ana": {"kimlik": "UCtest"}, "global": {"kimlik": "UCglobal"}}))
    monkeypatch.setattr(kanal, "KAYIT", f)

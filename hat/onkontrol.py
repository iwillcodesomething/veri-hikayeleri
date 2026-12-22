"""V13: üretim ve yükleme öncesi ön kontrol.

22 Aralık sabahı zamanlanmış bir yeniden deneme, oturumun GitHub erişimi geçersiz olduğu için paket dalına
ulaşamadı ve iş ancak sonunda "video dosyası yok" diye düştü. Ön kontrol bu tür sorunları işin başında, tek satırlık
çözümüyle yakalar:

- **GitHub:** depo ve (yüklemede) paket dalı `git ls-remote` ile okunabiliyor mu; git'in hata metninden oturum
  geçersiz / depo görünmüyor / ağ yok ayrımı. Kimlik istemi kapalıdır (oturum sorusuyla takılmaz).
- **Dal:** üretim `main` ya da `uretim/*` dalında; yerel main uzaktakinden geride mi.
- **Model:** Kokoro ses modeli dosyaları var ve boş değil.
- **Disk:** üretimde en az 6 GB, yüklemede paketin 3 katı (birleştirme + yükleme) boş yer.
- **Araçlar ve paketler:** ffmpeg/ffprobe, üretim için Python paketleri.
- **YouTube:** yükleme bu makinede yapılacaksa üç sır ortam değişkeni olarak var mı (değerleri yazılmaz).

Komut çıkışı: 0 hepsi tamam, 1 en az bir HATA. Uyarılar işi durdurmaz.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import config

DEPO = "https://github.com/iwillcodesomething/veri-hikayeleri"
URETIM_DISK_GB = 6.0
YUKLEME_DISK_MIN_GB = 2.0
MODEL_MIN_BYTES = 1_000_000
URETIM_MODULES = ("numpy", "pandas", "PIL", "yaml", "soundfile", "kokoro_onnx")

AUTH_PATTERNS = (
    r"authentication failed", r"could not read username", r"could not read password",
    r"invalid username or password", r"terminal prompts disabled", r"bad credentials",
    r"returned error: 40[13]", r"http 40[13]", r"permission denied", r"token.*(expired|revoked|invalid)",
    r"invalid credentials", r"permission to \S+ denied", r"oturum.*geçersiz",
)
NOT_FOUND_PATTERNS = (r"repository not found", r"not found", r"does not appear to be a git repository")
NETWORK_PATTERNS = (r"could not resolve host", r"timed out", r"failed to connect", r"connection refused",
                    r"network is unreachable", r"connection reset")


@dataclass
class Result:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ok: list[str] = field(default_factory=list)

    def markdown(self) -> str:
        lines = [f"HATA: {e}" for e in self.errors] + [f"UYARI: {w}" for w in self.warnings] + \
                [f"tamam: {o}" for o in self.ok]
        verdict = "Ön kontrol GEÇMEDİ: önce hataları giderin." if self.errors else "Ön kontrol geçti."
        return "\n".join(lines + ["", verdict])


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 40) -> tuple[int, str, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_ASKPASS="echo")
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", f"{cmd[0]}: komut yok"
    except subprocess.TimeoutExpired:
        return 124, "", f"{' '.join(cmd[:2])}: timed out"


def classify_git_error(stderr: str) -> str:
    """git'in hata metnini tek bir türe çevirir: 'oturum', 'bulunamadi', 'ag' ya da 'bilinmeyen'."""
    s = stderr.lower()
    if any(re.search(p, s) for p in AUTH_PATTERNS):
        return "oturum"
    if any(re.search(p, s) for p in NETWORK_PATTERNS):
        return "ag"
    if any(re.search(p, s) for p in NOT_FOUND_PATTERNS):
        return "bulunamadi"
    return "bilinmeyen"


GIT_MESSAGES = {
    "oturum": "GitHub oturumu geçersiz: {what} okunamadı. Bu oturumda depo yeniden bağlanmalı (sohbette depoyu "
              "ekleyip yeniden klonlayın); iş başlamadan durduruldu.",
    "bulunamadi": "{what} görünmüyor: depo bu oturuma bağlı değil ya da erişim yok (özel depolar yetkisiz "
                  "oturuma 'bulunamadı' döner). Depoyu oturuma ekleyin.",
    "ag": "GitHub'a ulaşılamadı ({what}); ağ sorunu. Birkaç dakika sonra yeniden deneyin.",
    "bilinmeyen": "{what} okunamadı: {detail}",
}


def check_github(res: Result, remote: str, branch: str | None = None, run=None) -> str | None:
    """Uzak depoyu (ve istenirse dalı) okur. Dalın son işleme kimliğini döner."""
    run = run or _run
    refs = [f"refs/heads/{branch}"] if branch else ["HEAD"]
    code, out, err = run(["git", "ls-remote", remote, *refs])
    what = f"depo ({remote})"
    if code != 0:
        kind = classify_git_error(err)
        detail = err.strip().splitlines()[-1] if err.strip() else f"çıkış kodu {code}"
        res.errors.append(GIT_MESSAGES[kind].format(what=what, detail=detail))
        return None
    if branch:
        line = next((ln for ln in out.splitlines() if ln.endswith(f"refs/heads/{branch}")), None)
        if not line:
            res.errors.append(f"Paket dalı yok: {branch} (paket `python -m hat paket-gonder` ile gönderilmemiş "
                              "ya da yayından sonra silinmiş).")
            return None
        res.ok.append(f"GitHub erişimi ve {branch} dalı")
        return line.split()[0]
    res.ok.append("GitHub erişimi")
    return out.split()[0] if out.split() else None


def check_branch(res: Result, repo: Path, remote: str, run=None) -> None:
    run = run or _run
    code, out, err = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo)
    if code != 0:
        res.errors.append(f"Çalışma klasörü bir git deposu değil ({repo}): depo klonlanmamış.")
        return
    name = out.strip()
    if name == "HEAD":
        res.warnings.append("Ayrık HEAD: üretim bir dalda yapılmalı (`git switch -c uretim/<tarih>-<konu>`).")
    elif name != "main" and not name.startswith("uretim/"):
        res.warnings.append(f"Dal '{name}': üretim normalde main'den açılan uretim/* dalında yapılır.")
    else:
        res.ok.append(f"dal {name}")
    code, out, _ = run(["git", "rev-parse", "main"], cwd=repo)
    local = out.strip() if code == 0 else None
    code, out, _ = run(["git", "ls-remote", remote, "refs/heads/main"])
    remote_sha = out.split()[0] if code == 0 and out.split() else None
    if local and remote_sha and local != remote_sha:
        code, _, _ = run(["git", "merge-base", "--is-ancestor", remote_sha, local], cwd=repo)
        if code != 0:
            res.warnings.append("Yerel main uzaktakinden geride: `git fetch origin main` ve dalı main'in üstüne alın.")


def check_model(res: Result) -> None:
    missing = [p for p in (config.KOKORO_MODEL, config.KOKORO_VOICES)
               if not p.is_file() or p.stat().st_size < MODEL_MIN_BYTES]
    if missing:
        res.errors.append("Ses modeli eksik ya da bozuk: " + ", ".join(p.name for p in missing)
                          + " → `python -m hat model`")
    else:
        res.ok.append("Kokoro ses modeli")


def _free_gb(path: Path) -> float:
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


def check_disk(res: Result, path: Path, need_gb: float, free_gb=_free_gb) -> None:
    free = free_gb(path)
    if free < need_gb:
        res.errors.append(f"Disk dolu: {free:.1f} GB boş, en az {need_gb:.1f} GB gerekli ({path}). "
                          "Eski build/ ve .cache/ klasörlerini silin.")
    elif free < need_gb * 1.5:
        res.warnings.append(f"Disk sınırda: {free:.1f} GB boş (gerekli {need_gb:.1f} GB).")
    else:
        res.ok.append(f"disk {free:.0f} GB boş")


def check_tools(res: Result, names=("ffmpeg", "ffprobe"), which=shutil.which) -> None:
    missing = [n for n in names if not which(n)]
    if missing:
        res.errors.append("Eksik araç: " + ", ".join(missing) + " (`apt-get install ffmpeg`)")
    else:
        res.ok.append("ffmpeg/ffprobe")


def check_modules(res: Result, names=URETIM_MODULES, find=importlib.util.find_spec) -> None:
    missing = [n for n in names if find(n) is None]
    if missing:
        res.errors.append("Eksik Python paketi: " + ", ".join(missing) + " → `pip install -r requirements.txt`")
    else:
        res.ok.append("Python paketleri")


def check_youtube_secrets(res: Result, env=None) -> None:
    from .yayin.google import ENV_NAMES
    env = os.environ if env is None else env
    missing = [n for n in ENV_NAMES if not env.get(n)]
    if missing:
        res.errors.append("YouTube sırları bu makinede yok: " + ", ".join(missing)
                          + ". Yükleme 'YouTube'a yükle' ya da 'Yayin kuyrugu' iş akışıyla yapılmalı.")
    else:
        res.ok.append("YouTube sırları (değerleri yazılmadı)")


def package_size_gb(folder: Path | None) -> float:
    if not folder or not Path(folder).is_dir():
        return 0.0
    return sum(p.stat().st_size for p in Path(folder).rglob("*") if p.is_file()) / 1e9


def uretim(repo: Path = config.ROOT, remote: str = DEPO, run=None, free_gb=_free_gb, which=shutil.which,
           find=importlib.util.find_spec, beceri_depo: str | None = None) -> Result:
    run = run or _run
    res = Result()
    check_github(res, remote, run=run)
    if beceri_depo:
        sub = Result()
        check_github(sub, beceri_depo, run=run)
        # beceriler danışma amaçlı: erişilemezse üretim durmaz
        res.warnings += [f"Beceri deposu: {e}" for e in sub.errors]
        res.ok += [f"beceri deposu ({o})" for o in sub.ok]
    check_branch(res, repo, remote, run=run)
    check_model(res)
    check_disk(res, config.BUILD_DIR, URETIM_DISK_GB, free_gb=free_gb)
    check_tools(res, which=which)
    check_modules(res, find=find)
    return res


def yukleme(branch: str | None, folder: Path | None = None, remote: str = DEPO, local_upload: bool = False,
            run=None, free_gb=_free_gb, which=shutil.which, env=None) -> Result:
    res = Result()
    if branch and not re.fullmatch(r"paket/[A-Za-z0-9._-]+", branch):
        res.errors.append(f"Geçersiz paket dalı: {branch}")
        return res
    check_github(res, remote, branch, run=run)
    if folder is not None and not Path(folder).is_dir():
        res.errors.append(f"Paket klasörü yok: {folder}")
    need = max(YUKLEME_DISK_MIN_GB, 3 * package_size_gb(folder))
    check_disk(res, Path(folder) if folder else config.ROOT, need, free_gb=free_gb)
    if local_upload:
        check_tools(res, which=which)
        check_youtube_secrets(res, env)
    return res
